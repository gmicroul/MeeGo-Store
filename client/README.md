# MeeGo Store · OnePlus 5T MeeGo

`meego-store 0.3.2-1+meego5.1`，支持 OnePlus 5T 的 MeeGo v5 ARM64 桌面及配套适配包 6.4 的 V6。入口为蓝色购物袋 **Store**。旧版 V6 适配包 6.2、6.3 限定 Store 最高为 0.3.1，请勿强制升级。

- **0.3.2 新增** [silisili](https://github.com/gmicroul/MeeGo-Store/releases/tag/silisili-v1.0.0)，位于「影音娱乐」。需要 `n9-store-v6` 6.4 或 `n9-settings` 6.1 搭配 LINUX DO。未匹配时显示原因；关闭任务卡后方可卸载。装卸后重新加载桌面生效。0.3.1 运行中的旧插件不会接受新包名。

- **0.3.1 新增** [LINUX DO、Notes 剪贴板补丁](https://github.com/gmicroul/MeeGo-Store/releases/tag/5t-v5-008) 的安装和卸载。先升级商店并重启。装卸前关闭对应任务卡，完成后保存工作并重新加载桌面，或重启手机。两个包可一起装完再加载。Notes 沿用原图标；LINUX DO 入口在桌面，阅读器的代理与商店分开设置。

- 首页列出应用，分类包含共享运行库。搜索支持名称、简介、分类和包名，按回车收起键盘。详情可查看单包大小、版本和直接依赖，已安装的四个应用可直接打开。
- 在详情页点“安装”，核对版本和大小后确认。下载时可取消，失败可再次点安装或升级。进入安装阶段后请勿关机。在“我的应用 → 检查更新 → 更新”查看新版本，按 `dpkg` 版本规则比较。卸载指南保留用户数据，桌面图标同步移除。商店自身禁止在界面卸载。商店升级需有已签名的旧版恢复包，升级后重启生效。
- 影院和屏幕录制可以独立安装。UTDeck 需要 Wine 和录屏，截图需要 UTDeck、录屏和影院。点击详情页列出的依赖按顺序逐个确认安装，按返回键回到原应用。卸载时先关闭任务卡，并先移除依赖此包的应用。Wine 在“分类 → 运行库”中，没有独立桌面图标。
- **0.3 启用后，装卸这四个应用和指南无需重启手机或桌面。** 安装完成即可从详情页打开，卸载后入口和相关任务卡会消失。截图悬浮按钮、快捷键和状态菜单跟随安装状态。原应用包在命令行打印的重启提示适用于旧桌面。以后若更新底层插件，仍需相应的商店更新和一次重新加载。
- “我的应用 → 下载代理”：默认直连。支持无需认证的 HTTP 代理，输入 `主机名:端口` 或 `IPv4:端口`，保存后自动检查更新。选择“直连”可关闭。地址保存在本机 `/root/.config/N9/meego-store.ini`，仅用于商店对 GitHub 的 HTTPS 请求。请使用可信代理，不要输入密码。代理失败时不会自动切换网络。
- 首次启动验证随附目录，联网时通过 GitHub Git Trees 和 Blobs API 匿名获取 `gmicroul/MeeGo-Store` 的 `main` 目录及签名。使用内置 `store.pub` 验证原始字节。未通过验证、同一修订号出现不同内容、修订号低于最近有效本地目录时均拒绝新目录。最近一次验证记录保存在 `/home/phablet/.cache/meego-store/verified`，缓存有效期 30 分钟。删除缓存会失去随附版本之后的修订记录。频繁手动检查可能触发 GitHub 的匿名限额，失败时仍可浏览已验证目录。
- `99-meego-store.conf` 在 `n9-shell` 和 `n9-compositor` 的私有挂载中组合桌面文件，检查已知布局和启动脚本摘要。桌面插件随商店加载，录屏和截图接口在应用未安装时禁用。商店事务结束时刷新入口；另外监听 `/var/lib/dpkg` 目录以处理系统包管理器对状态文件的原子替换。见 `FIDELITY.md`。
- Qt Quick 插件通过 `setpriv` 以 `phablet` 身份读取目录和下载。安装、升级、卸载都需要联网复核目录。独立的临时系统服务 `meego-store-job.service` 再次验签，核对修订号、包名、版本、架构、大小、SHA-256 和依赖。仅接受指定 GitHub 仓库的十个支持包，单包上限 160 MiB。APT 模拟如需连带更改其他包即拒绝。商店信任签名维护者，安装的包可能以管理员权限执行脚本。
- 在 `/var/lib/meego-store/` 保存已验证的目录和恢复包。`dpkg` 失败时尝试恢复；断电或恢复失败留下 `unfinished` 时停止后续写入。请先检查 `dpkg --audit`、日志、安装版本和文件校验，再由维护者完成恢复。不会自动强制移除依赖，也不会自动重启图形服务。

## 部署与卸载

**安装前确认系统可写。** 重启后 v5 的根分区可能恢复只读。可用 `findmnt -nro OPTIONS /` 查看，开头为 `ro` 时需先将系统切换为可写。0.2.0 在只读系统上可能提示“操作中断”，0.2.1 会明确说明。商店不改变系统挂载设置。根镜像与 `/home` 共享存储，检查 `df -h / /userdata` 的两处剩余空间。

0.3.1 可在商店内检查更新并升级。旧客户端只支持一个签名恢复版本，0.3.0 及更早版本请按首次安装方式直接升级：从 `client-v0.3.2` 下载 `meego-store_arm64.deb` 和 `SHA256SUMS`，核对发行来源并运行 `sha256sum -c --ignore-missing SHA256SUMS`，确认安装包校验成功后执行 `sudo dpkg -i ./meego-store_arm64.deb`。安装及移除仅重载 systemd 配置。**首次安装、升级或移除商店本身后，保存工作并确认没有通话、游戏、播放、录屏和其他安装任务，再重启手机一次。** 从 0.3.1 升级只需重新加载桌面。若移除商店，指南的桌面入口及动态刷新功能也会消失。

## 重建

进入仓库中的 `client/` 目录，使用 Ubuntu x86_64 和已构建 v5 工作树。需要 `out/n9-sdk`、`out/assembled-halium13-single-v5/system-root`、ARM64 交叉开发头文件、binutils-aarch64-linux-gnu、Python 3.11+、Pillow、OpenSSL 3、dpkg 和 xz。

将 [5t-v5-005](https://github.com/gmicroul/MeeGo-Store/releases/tag/5t-v5-005) 的四个 `*-meego_arm64.deb` 下载到 `~/Downloads/MeeGo-Store/5t-v5-005/` 或用 `STORE_PACKAGES` 指定目录。`src/desktop.py` 按内附签名目录校验安装包，只提取已发布的桌面 QML、适配脚本、平台与应用插件、悬浮按钮及许可。第三方材料见同一 Release 的 `NOTICES.md`。无需 Wine 包。

```sh
python3 -B -m unittest -v
V5=/path/to/meego-ubuntu-oneplus5t bash package
```

安装包与 SHA-256 校验文件在 `dist/`。内附只读目录、签名及公钥；不含签名私钥、GitHub 凭据、实机连接工具、原版商业客户端或 SDK。
