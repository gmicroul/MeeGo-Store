# MeeGo Store · OnePlus 5T MeeGo v5

`meego-store 0.2.1-1+meego5.1`，仅适配 OnePlus 5T 的 MeeGo v5 ARM64 桌面。入口为蓝色购物袋 **Store**，保留 v5 的状态栏、边缘手势和任务卡。可独立安装，兼容已验证的影院、录屏、UTDeck 和截图组合。

- 首页列出应用，分类包含共享运行库。搜索支持名称、简介、分类和包名，按回车收起键盘。详情可查看单包大小、版本和直接依赖，已安装的四个应用可直接打开。
- 在详情页点“安装”，核对版本和大小后确认。下载时可取消，失败可再次点安装或升级。进入安装阶段后请勿关机。在“我的应用 → 检查更新 → 更新”查看新版本，按 `dpkg` 版本规则比较。卸载指南保留用户数据，桌面图标同步移除。商店自身禁止在界面卸载。商店升级需有已签名的旧版恢复包，升级后重启生效。
- 影院和屏幕录制可以独立安装。UTDeck 需要 Wine 和录屏，截图需要 UTDeck、录屏和影院。点击详情页列出的依赖按顺序逐个确认安装，按返回键回到原应用。卸载时先关闭任务卡，并先移除依赖此包的应用。桌面扩展增删后请重启手机。Wine 在“分类 → 运行库”中，没有独立桌面图标。
- “我的应用 → 下载代理”：默认直连。支持无需认证的 HTTP 代理，输入 `主机名:端口` 或 `IPv4:端口`，保存后自动检查更新。选择“直连”可关闭。地址保存在本机 `/root/.config/N9/meego-store.ini`，仅用于商店对 GitHub 的 HTTPS 请求。请使用可信代理，不要输入密码。代理失败时不会自动切换网络。
- 首次启动验证随附目录，联网时通过 GitHub Git Trees 和 Blobs API 匿名获取 `gmicroul/MeeGo-Store` 的 `main` 目录及签名。使用内置 `store.pub` 验证原始字节。未通过验证、同一修订号出现不同内容、修订号低于最近有效本地目录时均拒绝新目录。最近一次验证记录保存在 `/home/phablet/.cache/meego-store/verified`，缓存有效期 30 分钟。删除缓存会失去随附版本之后的修订记录。频繁手动检查可能触发 GitHub 的匿名限额，失败时仍可浏览已验证目录。
- `99-meego-store.conf` 在 `n9-shell` 的私有挂载中组合桌面文件，检查已知布局和启动脚本摘要。见 `FIDELITY.md`。Qt Quick 插件通过 `setpriv` 以 `phablet` 身份读取目录和下载。安装、升级、卸载都需要联网复核目录。独立的临时系统服务 `meego-store-job.service` 再次验签，核对修订号、包名、版本、架构、大小、SHA-256 和依赖。仅接受指定 GitHub 仓库的七个支持包，单包上限 160 MiB。APT 模拟如需连带更改其他包即拒绝。商店信任签名维护者，安装的包可能以管理员权限执行脚本。
- 在 `/var/lib/meego-store/` 保存已验证的目录和恢复包。`dpkg` 失败时尝试恢复；断电或恢复失败留下 `unfinished` 时停止后续写入。请先检查 `dpkg --audit`、日志、安装版本和文件校验，再由维护者完成恢复。不会自动强制移除依赖，也不会自动重启图形服务。

## 部署与卸载

**安装前确认系统可写。** 重启后 v5 的根分区可能恢复只读。可用 `findmnt -nro OPTIONS /` 查看，开头为 `ro` 时需先将系统切换为可写。0.2.0 在只读系统上可能提示“操作中断”，0.2.1 会明确说明。商店不改变系统挂载设置。根镜像与 `/home` 共享存储，检查 `df -h / /userdata` 的两处剩余空间。

首次安装或从 0.1 迁移：从 `client-v0.2.1` 下载 `meego-store_arm64.deb` 和 `SHA256SUMS`，核对发行来源并运行 `sha256sum -c --ignore-missing SHA256SUMS`，确认安装包校验成功后执行 `sudo dpkg -i ./meego-store_arm64.deb`。0.2.0 可在商店内检查更新并升级。手动卸载为 `sudo dpkg -r meego-store`，保留缓存和偏好。安装及移除仅重载 systemd 配置。**保存工作并确认没有通话、游戏、播放、录屏和其他安装任务后重启手机，应用页才会显示新图标或版本。** 若移除商店，指南的桌面入口也会消失。

## 重建

进入仓库中的 `client/` 目录，使用 Ubuntu x86_64 和已构建 v5 工作树。需要 `out/n9-sdk`、`out/assembled-halium13-single-v5/system-root`、ARM64 交叉开发头文件、binutils-aarch64-linux-gnu、Python 3.11+、Pillow、OpenSSL 3、dpkg 和 xz。

```sh
python3 -B -m unittest -v
V5=/path/to/meego-ubuntu-oneplus5t bash package
```

安装包与 SHA-256 校验文件在 `dist/`。内附只读目录、签名及公钥；不含签名私钥、GitHub 凭据、实机连接工具、原版商业客户端或 SDK。
