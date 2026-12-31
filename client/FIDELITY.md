# Harmattan Store 对照记录

本地 Harmattan 源码中能查到 Ovi Store 的入口引用和通用 Qt Components，未找到 `ovistoreclient` 实现。参考 `QT_CO000/qt-components-1.3~git20120215/src/meego/{ToolBar,TabButton,PageStack}.qml`，并在 uMeeGo 模拟器上实际打开 `ovistoreclient.desktop` 对照。

- 启动器：原版名称 Store，蓝色购物袋 `icon-l-ovi-store`，单实例。使用 v5 已有图标、状态栏、手势、圆角和任务卡。
- 入口刷新：参考 `meegotouchhome-1.3.2/src/libmeegotouchhome/launcherdatastore.cpp` 的目录监听和入口增删。v5 的四个应用没有标准 desktop 文件，0.3 通过监听 dpkg 状态目录、核实安装状态和入口文件来更新桌面模型。只加载已适配的模块。
- 原版 480 宽参考：浅灰底，80 高标题，18 左边距，标题下有细线；底栏 72 高，左侧返回占 80，其余四个标签等宽。选中标签浅色，高光在顶部，暗色图标。标题、底栏和图标随宽度缩放。切换标签，列表进入子页，返回逐级回退。
- 搜索：标题位置显示蓝框圆角搜索栏，自动调出键盘，灰色大字提示。键盘收起后显示工具栏。我的页面顶端为 320 × 54 蓝色圆角按钮，下面是分隔列表。
- 偏差：原服务首页和分类只能看到错误及重试按钮。使用同款列表样式补齐中文目录与详情。将原版登录、反馈和支持换成本地已装应用及更新检查。键盘沿用 v5 中英文输入。无商店账户、付款、广告或评分。
- 服务：Qt Quick / GLES 合成，v5 shell 私有挂载，非特权目录进程、GitHub HTTPS API、OpenSSL 3、dpkg-query。0.2 新增商店独立代理设置和安装确认界面，软件包写入交给独立的临时 systemd 服务。
