import QtQuick
import "file:///home/phablet/n9-shell" as N9

N9.PersonalFrame {
    id: guide
    signal home()
    property int chapter: -1
    readonly property var pages: [
        ["浏览桌面", "解锁后左右滑动，在动态、应用和任务卡之间切换。应用列表可以上下滚动。\n\n轻点图标打开应用。要回到桌面，从屏幕左边或右边向内滑动。"],
        ["切换和关闭应用", "从屏幕侧边向内滑动可保留当前任务。在任务卡页面，轻点卡片继续使用，两指捏合或张开可改变卡片大小。\n\n从屏幕最上沿向下滑动可关闭当前应用。关闭游戏前，请先在游戏里保存并退出。"],
        ["使用商店", "打开蓝色购物袋 Store。底栏依次是返回、首页、分类、搜索和我的应用。\n\n在详情页检查版本和大小，再确认安装。下载期间可以取消。更新时请等待安装完成。卸载使用指南后，桌面图标也会消失。"]
        // EXTRA_CHAPTERS
    ]
    title:chapter<0?"使用指南":pages[chapter][0]
    detail:chapter<0?"MeeGo v5  ·  OnePlus 5T":(chapter+1)+" / "+pages.length
    canGoBack:true
    onBack:{if(chapter<0)home();else chapter=-1}
    action:chapter<0?"":chapter+1<pages.length?"下一篇":"目录"
    onActivated:chapter=chapter+1<pages.length?chapter+1:-1
    onChapterChanged:view.contentY=0
    Flickable {
        id:view;anchors.fill:parent;clip:true;contentHeight:body.height+54
        Column {
            id:body;width:view.width
            Repeater {
                model:guide.pages
                delegate:Rectangle {
                    required property int index
                    required property var modelData
                    visible:guide.chapter<0
                    width:body.width;height:174;color:area.pressed?"#b9e4f8":"transparent"
                    Text {x:46;height:parent.height;verticalAlignment:Text.AlignVCenter;text:parent.modelData[0];font.pixelSize:54;color:"#222"}
                    Text {anchors.right:parent.right;anchors.rightMargin:48;anchors.verticalCenter:parent.verticalCenter;text:"›";font.pixelSize:80;color:"#333"}
                    Rectangle {anchors.bottom:parent.bottom;height:2;width:parent.width;color:"#ccc"}
                    MouseArea {id:area;anchors.fill:parent;onClicked:guide.chapter=parent.index}
                }
            }
            Text {
                visible:guide.chapter>=0;x:46;topPadding:40;width:body.width-92;wrapMode:Text.Wrap
                text:visible?guide.pages[guide.chapter][1]:"";textFormat:Text.PlainText
                font.pixelSize:52;color:"#333";lineHeight:1.28
            }
        }
    }
}
