#!/usr/bin/env python3
"""从 EUI 6.0.069S 的 /system 原始镜像生成安装用块补丁（乐视 S40 Air L）。

背景：/system/etc/install-recovery.sh（inode 13，物理块 0x8000=32768，491 字节）
被 init.rc 的 flash_recovery 服务开机以 root 执行；把内容替换成
"原恢复逻辑 + 启动 /data/local/tvbridge/start.sh" 的 491 字节脚本（不足补换行），
即可实现开机自启桥接，且 inode/大小/权限都不变。

用法：
  python mk_install_recovery_block.py sys_persist.img -o ir_block.bin

输入 sys_persist.img 必须是本机原版/EUI 6.0.069S 的 mmcblk0p9 dump（512MB）。
生成后用设备校验收到的 md5 应与下面常量一致；写设备方法见 references/ha-bridge.md。
"""
import argparse
import hashlib
import struct
import sys

BLOCK_SIZE = 4096
IR_PHYS_BLOCK = 0x8000
IR_SIZE = 491
IR_ORIG_MD5 = "afef1282b639922743093f10d78c873e"
NEW_SCRIPT = b"""#!/system/bin/sh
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
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("-o", "--output", default="ir_block.bin")
    args = ap.parse_args()

    with open(args.image, "rb") as f:
        f.seek(IR_PHYS_BLOCK * BLOCK_SIZE)
        orig_block = f.read(BLOCK_SIZE)
    if len(orig_block) != BLOCK_SIZE:
        print("image too small", file=sys.stderr)
        return 1
    orig = orig_block[:IR_SIZE]
    if hashlib.md5(orig).hexdigest() != IR_ORIG_MD5:
        print("原 install-recovery.sh 内容不符（不是预期的 EUI 6.0.069S 镜像）", file=sys.stderr)
        return 1
    if len(NEW_SCRIPT) > IR_SIZE:
        print("新脚本超过 491 字节", file=sys.stderr)
        return 1
    new = NEW_SCRIPT + b"\n" * (IR_SIZE - len(NEW_SCRIPT))
    blk = new + orig_block[IR_SIZE:]
    with open(args.output, "wb") as f:
        f.write(blk)
    print("wrote", args.output, "md5", hashlib.md5(blk).hexdigest(), "(期望 eda317d8cda9800cdb17a83203a5c140)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
