# home-automation

家庭设备改造归档：Home Assistant 集成适配器、老设备刷机精简的文档、脚本与源码。这里是**存档备查**，不作为会被 agent 运行的 skill；设备的大二进制备份（固件、镜像、APK）放在私有备份仓，不在本仓。

## 目录

### [home-assistant/huawei-smarthome](home-assistant/huawei-smarthome/)

达伦阿拉丁神灯 X30 Pro（prod 2LIZ）接入 HA 的非官方华为鸿蒙智联集成适配器。含实体映射、协议字段备忘、实测结论与已知限制；依赖第三方插件 [duanyudan86/ha-huawei-smarthome](https://github.com/duanyudan86/ha-huawei-smarthome)，本目录只放自制适配器、不拷插件源码。

### [letv-s40-air-l](letv-s40-air-l/)

老乐视 S40 Air L（S40AirL / H5000 / MStar 918 / Android 4.3）去 15 秒开机广告、精简预装、ADB 常开、平台签名极简桌面替换的实战记录，以及接 Home Assistant 的整套方案（持久 root、install-recovery 开机钩子、busybox httpd root CGI 桥接、HA 自定义集成 letv_tv 设备卡片）。含完整操作手册、踩坑救砖、桌面源码、离线精简镜像补丁与系统补丁块。全部步骤只在 EUI 6.0.069S（`V2202RCN02C060069B04231S`）上验证过，其他版本不要照搬。

## 边界

- 本仓不含官方固件、厂商私钥、第三方 APK；平台签名用公开 AOSP testkey。
- 刷机、改机有风险，仅用于自己的设备。
