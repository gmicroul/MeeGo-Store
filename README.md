# MeeGo Store

OnePlus 5T · MeeGo · ARM64 应用目录

## 手机客户端

[下载 Store 0.3.2](https://github.com/gmicroul/MeeGo-Store/releases/tag/client-v0.3.2) · [安装、源码与构建说明](client/) · [Harmattan 界面对照](client/FIDELITY.md)

Store 0.3.1 可从 **我的应用 → 检查更新 → 更新 → MeeGo Store** 升级至 0.3.2。安装前确认系统可写。原生 V6 需商店适配包 `n9-store-v6` 6.4；仍用 6.2 或 6.3 的设备请保留 0.3.1。商店升级后请保存工作并重新加载桌面。

**0.3.2 新增 [silisili](https://github.com/gmicroul/MeeGo-Store/releases/tag/silisili-v1.0.0)**。在 **分类 → 影音娱乐** 或搜索「哔哩哔哩」找到应用。支持 V6 商店适配包 6.4，或 `n9-settings` 6.1 搭配 LINUX DO 的桌面。未适配的桌面只展示详情。装卸前关闭任务卡，完成后重新加载桌面。卸载保留本地收藏、历史和登录状态，清除登录状态请先在应用中退出账号。

**0.3.1 新增 [LINUX DO 和 Notes 剪贴板补丁](https://github.com/gmicroul/MeeGo-Store/releases/tag/5t-v5-008)。** 旧版若显示“待上架”，请先升级商店并重启。装卸这两项前关闭对应任务卡，完成后保存工作并重新加载桌面或重启手机。可一起安装后再加载。

装卸小宝影院、屏幕录制、UTDeck、截图和指南时，桌面会自动刷新，无需重启。安装完成可直接点“打开”。卸载前请关闭相应任务卡，停止录屏或等待截图完成。商店不会自行重启桌面。

在商店中打开 **[使用指南](guide/)** 的详情页，即可确认安装、升级或卸载。下载可取消，卸载保留用户数据。**我的应用 → 下载代理** 可选填 HTTP 代理（主机名或 IPv4 地址及端口），默认直连，不更改系统网络设置。

## 应用目录

**已上架：** [使用指南 1.1.0](https://github.com/gmicroul/MeeGo-Store/releases/tag/guide-v1.1.0)、[商店 0.3.2](https://github.com/gmicroul/MeeGo-Store/releases/tag/client-v0.3.2) 及下列八个包。商店自身仅接受带恢复包的升级，禁止在应用内卸载自身。

[阅读器、便签补丁及源码](https://github.com/gmicroul/MeeGo-Store/releases/tag/5t-v5-008) · [其余五个安装包、第三方许可与源码](https://github.com/gmicroul/MeeGo-Store/releases/tag/5t-v5-005) · 点详情页中的依赖名称可逐个安装。

| 应用 | 功能 | 安装包 | 安装后约占 |
| --- | --- | ---: | ---: |
| [silisili](https://github.com/gmicroul/MeeGo-Store/releases/tag/silisili-v1.0.0) | 哔哩哔哩非官方客户端，含搜索、分集、播放、评论和本地收藏 | 119 KiB | 348 KiB |
| LINUX DO | 免登录阅读，福利羊毛、前沿快讯各最多 20 条，每页 10 条；独立代理 | 51 KiB | 188 KiB |
| Notes 剪贴板补丁 | 原 Notes 中长按选词、调整选区、剪切、复制、粘贴、全选 | 4.3 KiB | 44 KiB |
| 小宝影院 | 影片浏览与播放 | 30.13 MiB | 116.5 MiB |
| 屏幕录制 | 屏幕录制与保存 | 258 KiB | 1.16 MiB |
| 截图 | 悬浮相机、组合键、状态菜单 | 272 KiB | 1.14 MiB |
| UTDeck | 部分 32 位 Windows 窗口游戏 | 50 KiB | 224 KiB |
| UTDeck Wine 运行库 | 游戏运行环境 | 122.6 MiB | 1003.5 MiB |

表格按单个包统计。影院和录屏可以单独安装。全套安装顺序示例：**小宝影院 → 屏幕录制 → UTDeck Wine 运行库 → UTDeck → 截图**。Wine 位于“分类 → 运行库”。截图依赖前三个桌面应用，UTDeck 依赖录屏和 Wine；卸载时先移除依赖它们的应用。商店不提供游戏本体和用户数据。

## 读取目录

1. 读取 [`index.json`](index.json) 和 [`index.json.sig`](index.json.sig)。客户端应从同一个 Git 提交读取两份文件，避免更新时版本错位。
2. 用随客户端预置的 `store.pub` 验证原始 JSON 字节的 Ed25519 签名，再解析内容。首次信任公钥时需通过独立可信渠道核对。不要随每次更新替换信任的公钥。
3. 只接受支持的 `schema`、设备、系统和架构。保存最近成功验证的 `revision`，拒绝回退。网络或校验失败时保留已验证的旧目录。
4. `status: pending` 表示仅展示，隐藏下载和更新入口。`runtime: true` 表示共享运行库。`bytes` 与 `installedBytes` 的单位均为字节；`depends` 来自 Debian 控制字段。客户端不能按字符串大小比较 Debian 版本。
5. `status: available` 的已支持包根据 `release` 标签从本仓库下载 `<包名>_arm64.deb`。`previous` 为恢复所需旧版本信息。客户端内附目录固定在编包前的已签名修订，联网刷新后可见商店自身的最新包摘要。

在本地检查签名（OpenSSL 3）：

```sh
openssl pkeyutl -verify -pubin -inkey store.pub -rawin -in index.json -sigfile index.json.sig
```

## 维护签名目录和草稿

需要 Python 3.11+、OpenSSL 3、dpkg、Git。上传时另需 GitHub CLI，账号须具备本仓库写权限。脚本仅处理 `catalog.json` 指定的包，不会递归上传目录。

```sh
python3 tools/store.py verify
python3 -m unittest discover -s tests
```

八个应用及运行库包默认放在 `~/Downloads/<包名>/<包名>_<版本>_arm64.deb`，Wine 运行库与 UTDeck 放在同一目录，可用 `--source` 指定其他根目录。商店和指南由 `bash client/package` 及 `bash guide/package` 在各自 `dist/` 下构建。每个包旁边须有同名的 `.deb.sha256` 校验文件。验证现有签名目录无需重建安装包。

1. 修改 `catalog.json`。内容变化时递增 `revision`，新一批包使用新的 `batch`。
2. 维护者执行 `python3 tools/store.py sign`。匹配的私钥保存在仓库以外的 `~/.config/meego-store/signing.pem`，权限 `0600`。请离线备份私钥，勿将它提交或上传。
3. 如有待上架包，`python3 tools/store.py stage --out dist` 在全新目录生成草稿附件，只包含待上架包、完整签名目录和校验清单。运行 `cd dist` 后用 `sha256sum -c SHA256SUMS` 复核。
4. 审核变更，提交目录、签名和工具，推送到 `main`。回到仓库根目录运行 `python3 tools/store.py draft`。它检查远端提交与本地包，创建或续传同一提交的草稿，逐项比对 GitHub 上的大小和摘要，遇到不匹配即停止。

脚本不会发布草稿。公开安装包前须逐项确认分发权、许可证、对应源码和依赖，核对公开附件后另行签发可下载目录。仅在网页上发布 Release 不会改变 `pending` 状态。
