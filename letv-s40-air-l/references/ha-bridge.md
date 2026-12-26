# 接 Home Assistant：持久 root + 开机自启 HTTP 桥接 + HA 设备卡片

> 2026-12-26 落地并冷重启验收通过（EUI 6.0.069S，IP 192.168.2.108）。
> 相关文件：`bridge/`（电视端脚本，部署到 `/data/local/tvbridge/`）、`ha/letv_tv/`（HA 自定义集成源码）、`assets/system-patches/procmem_patch2.bin`（持久 root 块补丁，12288B，md5 `0bc88ae41922179fed4b89f04f1ac08c`，写物理块 127948 起 3 块）、`assets/system-patches/ir_block.bin`（开机钩子块补丁，4096B，md5 `eda317d8cda9800cdb17a83203a5c140`，写物理块 32768）、`scripts/mk_install_recovery_block.py`（生成 ir_block.bin）。

## 0. 从镜像/电视复现全流程（速查）

```sh
# A. 持久 root（需先在临时 root 下；procmem_patch2.bin 来自 dcow 改出的 9500B 载荷补齐成 3 块）
busybox setuidgid 1000 busybox dd if=/dev/block/mmcblk0p9 of=/data/sys_persist.img bs=1M  # 512MB，可省
# 把 procmem_patch2.bin 推到 /data/local/tmp 后：
busybox setuidgid 1000 busybox dd if=/data/local/tmp/procmem_patch2.bin of=/dev/block/mmcblk0p9 bs=4096 seek=127948 conv=notrunc
# 回读 md5 应为 0bc88ae41922179fed4b89f04f1ac08c；冷重启后 /system/xbin/procmem id -> uid=0

# B. 开机钩子（写 1 块）
busybox setuidgid 1000 busybox dd if=/data/local/tmp/ir_block.bin of=/dev/block/mmcblk0p9 bs=4096 seek=32768 count=1 conv=notrunc
# 回读该块 md5 应为 eda317d8cda9800cdb17a83203a5c140；冷重启后文件视角才变成新脚本

# C. 桥接文件：把 bridge/ 下 start.sh 与 www/ 推到 /data/local/tvbridge（先 root mkdir + chmod 777 目录），
#    adb shell chmod 755 start.sh www/cgi-bin/*；冷重启后 httpd 自动监听 18760

# D. HA：复制 ha/letv_tv/ 到 /config/custom_components/letv_tv/，重启，
#    设置→设备与服务→添加集成→「乐视电视 S40 Air L 桥接」（host 192.168.2.108 / port 18760）
```
## 1. 持久 root（写入 /system）

`/system/xbin/procmem` 被替换成常驻 root 载荷（9500 字节，md5 `9b1f335f030c4e636d5a12c2574db0aa`，仍是 setuid，权限 `-rwsr-sr-x root root`）。

- root 后 `busybox setuidgid 1000 dd if=/dev/block/mmcblk0p9 of=/data/sys_persist.img bs=1M` dump /system
- 解析 ext4：procmem inode 1287，extent `(0, phys 127948, 3 blocks)`，回写 3 个 4096 块（`setuidgid 1000 dd ... seek=127948 conv=notrunc`）
- 冷重启后直接 `/system/xbin/procmem id` → `uid=0(root)`；调用方式：`/system/xbin/procmem /path/script.sh`
- root 能力缺 CAP_SYS_ADMIN / CAP_DAC_OVERRIDE / CAP_FOWNER：不能 remount /system，不能 chmod 别人的文件，块设备需 `busybox setuidgid 1000`

## 2. 开机自启钩子

`/init.rc` 里 `service flash_recovery /system/etc/install-recovery.sh`（class main, oneshot）开机以 root 执行。该文件 inode 13，物理块 `0x8000`（32768），大小 491 字节；用离线改块写入同长度新脚本（尾部追加启动桥接，不足 491 补换行），**inode/size 不变**。

原 `install-recovery.sh` 内容（491 字节，备份）：

```sh
#!/system/bin/sh
if [ -f /system/recovery.img ]; then
  log -t recovery "Installing new recovery image"
  dd if=/system/recovery.img of=/dev/block/platform/mstar_mci.0/by-name/recovery conv=fdatasync
  log -t recovery "Delete recovery.img"
  mount -o remount rw /system
  rm /system/recovery.img
  ./system/update_recovery_sign recovery /system/secure_info_recovery.bin
  rm /system/secure_info_recovery.bin
  mount -o remount ro /system
else
  log -t recovery "Recovery image not exist"
fi
```

替换后的内容（477 字节 + 14 个换行补齐到 491）：

```sh
#!/system/bin/sh
# letv tvbridge hook (orig install-recovery.sh backed up in home-automation)
if [ -f /system/recovery.img ]; then
  log -t recovery "Installing new recovery image"
  dd if=/system/recovery.img of=/dev/block/platform/mstar_mci.0/by-name/recovery conv=fdatasync
  log -t recovery "Delete recovery.img"
  ./system/update_recovery_sign recovery /system/secure_info_recovery.bin
fi
if [ -x /data/local/tvbridge/start.sh ]; then
  /data/local/tvbridge/start.sh &
fi
```

设备侧写入：`busybox setuidgid 1000 dd if=ir_block.bin of=/dev/block/mmcblk0p9 bs=4096 seek=32768 count=1 conv=notrunc`，回读块 md5 `eda317d8cda9800cdb17a83203a5c140`。写块后设备上 `cat 文件` 还是旧内容（page cache），冷重启才变，不要误判失败。

## 3. 桥接（/data/local/tvbridge/）

- `start.sh`：`/system/bin/busybox pkill -f "httpd -p 18760"; /system/bin/busybox httpd -p 18760 -h /data/local/tvbridge/www`
- `www/cgi-bin/`（CGI 以 root 执行；注意 4.3 mksh 无 `printf` 内置，要用 `/system/bin/busybox printf`）：

| 路径 | 作用 |
| --- | --- |
| `/cgi-bin/state` | `{"screen":"true/false","wake":"Awake/Asleep","app":"包名/.Activity"}` |
| `/cgi-bin/key?code=` | `HOME/BACK/UP/DOWN/LEFT/RIGHT/OK/VOLUP/VOLDOWN/POWER/MENU/MUTE/PLAYPAUSE` 或数字键值；`input keyevent` 注入 |
| `/cgi-bin/app?pkg=` | `monkey -p pkg -c android.intent.category.LAUNCHER 1` 启 App |
| `/cgi-bin/apps` | `pm list packages -3` |
| `/cgi-bin/vol?v=up|down|mute` | 音量键 |
| `/cgi-bin/shutdown` | 1 秒后 `svc power shutdown` |
| `/`（index.html） | 手机浏览器简易遥控页 |

实测（2026-12-26）：启 Kodi/腾讯视频、HOME、方向、state 正常；`/data/local/tvbridge` 目录需先 root mkdir 并 chmod 777 才能 adb push，推送后 `chmod 755`。

## 4. 能力与限制

- 能：读前台 App / 亮灭屏；发按键（方向/确定/返回/主页/菜单/音量/静音/电源）；启已安装 App；音量键；关机（`svc power shutdown`，关后只能遥控器开）
- 浅睡（无操作自动熄屏，mWakefulness=Asleep 且网络在线）时发 POWER(26) 能唤醒
- **真待机（POWER 键待机 / 关机）会断网**，HTTP 与 adb 全失联，只能遥控器开机；不能切 HDMI 信号源

## 5. Home Assistant 侧

台式机 WSL UbuntuHA：`/opt/homeassistant/config/packages/letv_tv.yaml`，`configuration.yaml` 的 `homeassistant:` 下加 `packages: !include_dir_named packages`。

- `sensor.le_shi_dian_shi_dang_qian_ying_yong`（前台 App 字符串，属性 screen/wake）
- `binary_sensor.le_shi_dian_shi_ping_mu`（屏幕亮）
- `rest_command.letv_key / letv_app / letv_vol / letv_shutdown`
- 脚本 `script.letv_home/back/ok/up/down/left/right/vol_up/vol_down/mute/kodi/tencent/shutdown/power`
- HA 启动：`wsl -d UbuntuHA -e bash /usr/local/bin/ha-start.sh`（含 dockerd 启动与 `exec tail -f /dev/null` 保活）

## 6. 设备卡片（custom component，2026-12-26 补）

`/opt/homeassistant/config/custom_components/letv_tv/`（源码同步在本仓 `ha/letv_tv/`），走 config entry：
- `.storage/core.config_entries` 里的条目：domain `letv_tv`、unique_id `s40airl`、data `{host: 192.168.2.108, port: 18760}`、title `乐视电视 S40 Air L`（也可以用 HA 界面「添加集成 → 乐视电视 S40 Air L 桥接」走 config flow 添加）
- 设备：`乐视电视 S40 Air L`（Letv / S40 Air L / EUI 6.0.069S），全部实体挂在它下面：
  - `media_player.letv_tv`：开关（on=亮屏/off=熄屏，unavailable=失联）、音量+/-、静音、切源（主页/Kodi/腾讯视频/CIBN 等）
  - `sensor.letv_tv_app`（当前应用）、`binary_sensor.letv_tv_screen`（屏幕亮）
  - 按钮 11 个：`button.letv_tv_home/back/up/down/left/right/ok/vol_up/vol_down/mute/shutdown`
- 旧 `packages/letv_tv.yaml` 已停用，挪到 `config/letv_tv.yaml.old-rest`；`configuration.yaml` 不再需要 letv 的 YAML 平台段
- 注意 config entry 不能在 HA 运行时手改 `.storage`，要 `docker stop homeassistant` 后改再启