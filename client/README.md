# MeeGo Store · OnePlus 5T MeeGo v5

`meego-store 0.1.0-1+meego5.1`，ARM64 中文目录预览版。桌面入口为蓝色购物袋 **Store**，保留 v5 的状态栏、边缘手势和任务卡。仅适配已装 `screenshot-meego 1.0-1+meego5.1` 及其完整依赖的 v5 桌面。

- 首页列出应用，分类包含共享运行库。搜索支持名称、简介、分类和包名，按回车收起键盘。详情可查看单包大小、版本和直接依赖，已安装的四个应用可直接打开。
- 在“我的应用”选择“检查更新”。仅对目录中的 ARM64 包，按 `dpkg` 版本规则比较。首批目录为待上架预览，未提供下载安装、升级和卸载操作。不会访问草稿、游戏、相册或用户文档。
- 首次启动验证随附目录，联网时通过 GitHub Git Trees 和 Blobs API 匿名获取 `gmicroul/MeeGo-Store` 的 `main` 目录及签名。使用内置 `store.pub` 验证原始字节。未通过验证、同一修订号出现不同内容、修订号低于最近有效本地目录时均拒绝新目录。最近一次验证记录保存在 `/home/phablet/.cache/meego-store/verified`，缓存有效期 30 分钟。删除缓存会失去随附版本之后的修订记录。频繁手动检查可能触发 GitHub 的匿名限额，失败时仍可浏览已验证目录。
- Qt Quick 插件在桌面内运行，通过 `setpriv` 以 `phablet` 启动独立 Python 目录读取进程。仅查询包状态，无安装服务。`99-meego-store.conf` 使用 `n9-shell` 的私有挂载，在截图启动脚本生成临时 QML 时合并 Store 入口。不会写入已有桌面、应用或合成器文件。见 `FIDELITY.md`。

## 部署与卸载

仅限上述系统与依赖。`sudo dpkg -i meego-store_0.1.0-1+meego5.1_arm64.deb`；卸载为 `sudo dpkg -r meego-store`。安装及移除仅重载 systemd 配置。保存工作并确认没有通话、游戏、播放、录屏和其他安装任务后，运行 `sudo systemctl restart n9-shell` 或重启。卸载保留已验证的用户缓存。

## 重建

进入仓库中的 `client/` 目录，使用 Ubuntu x86_64 和已构建 v5 工作树。需要 `out/n9-sdk`、`out/assembled-halium13-single-v5/system-root`、ARM64 交叉开发头文件、binutils-aarch64-linux-gnu、Python 3.11+、Pillow、OpenSSL 3、dpkg 和 xz。

```sh
python3 -B -m unittest -v
V5=/path/to/meego-ubuntu-oneplus5t bash package
```

安装包与 SHA-256 校验文件在 `dist/`。内附只读目录、签名及公钥；不含签名私钥、GitHub 凭据、实机连接工具、原版商业客户端或 SDK。
