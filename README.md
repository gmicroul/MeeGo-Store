# MeeGo Store

OnePlus 5T · MeeGo v5 · ARM64 应用目录

## 手机客户端

[Store 0.1.0 源码与构建说明](client/) · [Harmattan 界面对照](client/FIDELITY.md)

当前版本支持浏览、分类、搜索、离线缓存、打开已安装应用和检查更新。客户端从 GitHub 匿名读取签名目录。检查更新只比较版本，不会更改设备上的软件包。

**兼容性：** 0.1.0 依赖 `screenshot-meego 1.0-1+meego5.1` 及其桌面组件，不能单独安装到空白 v5 系统。请勿强制移除依赖或跳过版本检查。在线安装、升级与卸载尚未开放。开放前需将商店启动与各应用解耦，验证软件包来源、依赖检查、失败恢复和保留用户数据的卸载流程。

## 应用目录

**首批应用待上架。** 可以查看版本、体积和依赖。安装包通过 GitHub Release 草稿交给有权限的维护者审核。当前没有公开下载地址。

| 应用 | 功能 | 安装包 | 安装后约占 |
| --- | --- | ---: | ---: |
| 小宝影院 | 影片浏览与播放 | 30.13 MiB | 116.5 MiB |
| 屏幕录制 | 屏幕录制与保存 | 258 KiB | 1.16 MiB |
| 截图 | 悬浮相机、组合键、状态菜单 | 272 KiB | 1.14 MiB |
| UTDeck | 部分 32 位 Windows 窗口游戏 | 50 KiB | 224 KiB |
| UTDeck Wine 运行库 | 游戏运行环境 | 122.6 MiB | 1003.5 MiB |

表格按单个包统计。当前版本的“截图”依赖小宝影院、屏幕录制和 UTDeck 的桌面集成，UTDeck 又依赖录屏和 Wine。从空白 v5 系统安装时需计入这些依赖。商店不提供游戏本体和用户数据。

## 读取目录

1. 读取 [`index.json`](index.json) 和 [`index.json.sig`](index.json.sig)。客户端应从同一个 Git 提交读取两份文件，避免更新时版本错位。
2. 用随客户端预置的 `store.pub` 验证原始 JSON 字节的 Ed25519 签名，再解析内容。首次信任公钥时需通过独立可信渠道核对。不要随每次更新替换信任的公钥。
3. 只接受支持的 `schema`、设备、系统和架构。保存最近成功验证的 `revision`，拒绝回退。网络或校验失败时保留已验证的旧目录。
4. `status: pending` 表示仅展示，隐藏下载和更新入口。`runtime: true` 表示共享运行库。`bytes` 与 `installedBytes` 的单位均为字节；`depends` 来自 Debian 控制字段。客户端不能按字符串大小比较 Debian 版本。

在本地检查签名（OpenSSL 3）：

```sh
openssl pkeyutl -verify -pubin -inkey store.pub -rawin -in index.json -sigfile index.json.sig
```

## 维护首批草稿

需要 Python 3.11+、OpenSSL 3、dpkg、Git。上传时另需 GitHub CLI，账号须具备本仓库写权限。脚本仅处理 `catalog.json` 指定的包，不会递归上传目录。

```sh
python3 tools/store.py verify
python3 -m unittest discover -s tests
```

源包默认放在 `~/Downloads/<包名>/<包名>_<版本>_arm64.deb`，Wine 运行库与 UTDeck 放在同一目录。每个包旁边须有同名的 `.deb.sha256` 校验文件。可用 `--source` 指定其他根目录。

1. 修改 `catalog.json`。内容变化时递增 `revision`，新一批包使用新的 `batch`。
2. 维护者执行 `python3 tools/store.py sign`。匹配的私钥保存在仓库以外的 `~/.config/meego-store/signing.pem`，权限 `0600`。请离线备份私钥，勿将它提交或上传。
3. `python3 tools/store.py stage --out dist` 在全新目录生成草稿附件。运行 `cd dist` 后用 `sha256sum -c SHA256SUMS` 复核。每批附件用固定包名，版本和摘要记录在该批签名索引中。
4. 审核变更，提交目录、签名和工具，推送到 `main`。回到仓库根目录运行 `python3 tools/store.py draft`。它检查远端提交与本地包，创建或续传同一提交的草稿，逐项比对 GitHub 上的大小和摘要，遇到不匹配即停止。

脚本不会发布草稿。公开安装包前须逐项确认分发权、许可证、对应源码和依赖，核对公开附件后另行签发可下载目录。仅在网页上发布 Release 不会改变 `pending` 状态。
