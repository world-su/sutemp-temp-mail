# 邮闪 SuTemp
临时邮箱：打开即生成一次性匿名邮箱，验证码自动提取，10分钟-1天有效期。
Live: https://flash.world-su.com/ （邮箱域 @tmp.world-su.com）
后端：Postfix catch-all + Python API，自愈巡检/自动清理/磁盘配额。
防滥用：API 按 IP 限流（注册 30 次/小时、收件箱 60 次/分钟、其他 120 次/分钟，超限 429），单 IP 同时有效地址 ≤20、全局 ≤5000；只存储已注册未过期地址的来信，单邮箱最多 100 封；地址有效期最长 1 天到期销毁；nginx /api/ 5r/s burst 20；Postfix 客户端连接/消息/收件人频率限制。滥用举报 su@world-su.com。
