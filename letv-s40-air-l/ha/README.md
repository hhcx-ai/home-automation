# Home Assistant 侧：custom component `letv_tv`

本目录是 HA 自定义集成源码（`letv_tv/`），配合电视端 HTTP 桥接（`../bridge/`，端口 18760）使用。已在 HA 2026.12.3 验证。

## 安装

1. 把 `letv_tv/` 整个目录复制到 HA 配置目录：`/config/custom_components/letv_tv/`（WSL UbuntuHA 里是 `/opt/homeassistant/config/custom_components/letv_tv/`）。
2. 重启 Home Assistant。
3. 添加集成：**设置 → 设备与服务 → 添加集成 → 搜索「乐视电视 S40 Air L 桥接」**，主机填 `192.168.2.108`、端口 `18760`（集成了配置流，会先探测 `/cgi-bin/state`）。
   - 也可以在 HA 停止时把条目写进 `.storage/core.config_entries`（domain `letv_tv`、unique_id `s40airl`、data `{host,port}`），重启即加载；不要在线改 `.storage`。
4. 添加后在「设置 → 设备与服务 → 设备」里出现设备 **乐视电视 S40 Air L**（厂商 Letv / 型号 S40 Air L / EUI 6.0.069S）。

## 实体（全部挂在同一设备下）

| 实体 | 说明 |
| --- | --- |
| `media_player.letv_tv` | 主实体：on=亮屏 / off=熄屏 / unavailable=失联；音量加/减、静音、切源（主页/Kodi/腾讯视频/CIBN 等）。turn_on 仅在熄屏时发 POWER 键（浅睡可唤醒）；turn_off 发 POWER 键=待机（**会断网，只能遥控器再开**） |
| `sensor.letv_tv_app` | 当前前台应用（属性 screen / wake） |
| `binary_sensor.letv_tv_screen` | 屏幕亮（device_class: power） |
| `button.letv_tv_home` / `_back` / `_up` / `_down` / `_left` / `_right` / `_ok` | 遥控按键 |
| `button.letv_tv_vol_up` / `_vol_down` / `_mute` | 音量 |
| `button.letv_tv_shutdown` | 关机（`svc power shutdown`，关后只能遥控器开） |

轮询周期 10s（DataUpdateCoordinator）；电视待机断网时实体变 unavailable，开机恢复后自动恢复。

## 开发备注

- 多平台（media_player / sensor / binary_sensor / button）走 `async_setup_entry`，共用 coordinator；`device_info()` 用 `identifiers={(letv_tv, s40airl)}` 合并为一个设备。
- 只有 config entry 创建设备；纯 YAML 平台在 HA 2026.12 不再自动登记设备（只出实体，见 `references/ha-bridge.md`）。
- 如果实体 ID 建出来带中文拼音（如 `sensor.dang_qian_ying_yong`），可在 HA 停容器时改 `.storage/core.entity_registry` 的 `entity_id` 字段，再启动。
