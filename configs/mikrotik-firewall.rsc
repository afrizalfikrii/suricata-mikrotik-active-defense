[admin@CHR] > /ip firewall raw export
# 2026-12-06 03:35:59 by RouterOS 7.24.7
# system id = C15Jd2onptE
#
/ip firewall raw
add action=drop chain=prerouting comment="Auto-Drop Suricata IPS" \
    src-address-list=SURICATA_BLOCKLIST
[admin@CHR] > 
[admin@CHR] > /user group export
# 2026-12-06 03:36:01 by RouterOS 7.24.7
# system id = C15Jd2onptE
#
/user group
add name=suricata-group policy="read,write,api,rest-api,!local,!telnet,!ssh,!ftp\
    ,!reboot,!policy,!test,!winbox,!password,!web,!sniff,!sensitive,!romon"
[admin@CHR] > 
