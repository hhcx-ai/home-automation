#!/system/bin/sh
# tvbridge: 启动 HTTP 桥接 (busybox httpd, CGI 以 root 运行)
BB=/system/bin/busybox
P=/data/local/tvbridge
$BB pkill -f "httpd -p 18760" 2>/dev/null
sleep 1
$BB httpd -p 18760 -h $P/www
