# 一加平板 3 Pro HyperOS

面向一加平板 3 Pro（OPD2513）的 HyperOS 移植更新分发仓库。

当前适配基线为 ColorOS `17.0.1.200(CN01)` 与 shuntian `OS4.0.11.0.XFPCNXM`。在线更新功能正在接入，实际可安装版本、来源版本及验收范围以 Releases 说明和签名更新索引为准。

## 在线更新

安装带项目 OTA 证书和更新器的接入基线后，可在 Android 内检查、下载并安装更新，重启进入目标槽，随后完成 Virtual A/B 快照合并。

更新器自动匹配普通解锁／GBL 假回锁，以及原厂／KernelSU 两个维度。日常升级保留对应启动配置。安装前核对机型、来源分区和签名，目标槽准备由原生更新流程执行。

正式更新源地址为 `https://github.com/liujixings/OPD2513-HyperOS/releases/latest/download/feed.json`。

## Release 附件

- `feed.json` 为项目签名的更新索引，包含各来源版本的升级路径。
- 原生载荷和预检元数据使用签名索引中的固定版本下载地址，并绑定大小及 SHA-256。
- 较大载荷可拆成小于 2 GiB 的附件，更新器逐片下载、校验并合并后提交给系统引擎。
- `ota.crt` 为项目 OTA 公共证书，签名私钥由构建端保管。
- `SHA256SUMS` 与 `assets.json` 记录本版附件信息。

## 安装配置

| 环境 | 更新配置 |
| --- | --- |
| 普通解锁 | 普通版 vendor、vendor_boot 和 vbmeta |
| GBL 假回锁 | GBL 配置、适配的 ABL 和橙狐 |
| 原厂 init_boot | 保留兼容的原厂状态 |
| KernelSU init_boot | 保留兼容的 KernelSU 状态 |

普通解锁与 GBL 各自使用对应升级路径。每个版本的 A/B 切槽、首次启动、Root 与快照合并结果在发布说明中记录。
