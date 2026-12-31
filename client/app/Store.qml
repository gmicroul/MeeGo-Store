import QtQuick
import N9.Store 1.0
import "file:///home/phablet/n9-shell" as N9

Rectangle {
    id: page
    signal launch(string name)
    signal home()
    color: "#eff0f1"
    clip: true
    readonly property real u: width / 480
    readonly property var dataSet: Catalog.state
    readonly property var all: dataSet.rows || []
    readonly property var apps: all.filter(a=>!a.runtime)
    readonly property var groups: all.map(a=>a.category).filter((v,i,a)=>a.indexOf(v)===i)
    readonly property var updates: all.filter(a=>a.newer)
    readonly property var titles: ["Store","分类","搜索","我的应用"]
    property int tab: 0
    property string group: ""
    property string selected: ""
    property bool typing: false
    readonly property var details: all.find(a=>a.package===selected) || null
    readonly property bool searching: tab===2 && !details
    readonly property string filter: search.text.toLowerCase().trim()
    readonly property var results: {
        if (tab===1) return all.filter(a=>a.category===group)
        if (tab===2) return !filter ? [] : all.filter(a=>(a.name+" "+a.category+" "+a.package+" "+a.description).toLowerCase().includes(filter))
        if (tab===3) return group ? updates : all.filter(a=>a.installed)
        return apps
    }
    function shortcut(pkg){
        switch(pkg){
        case "screenshot-meego":return "截图"
        case "sail-recorder-meego":return "录屏"
        case "ibaotv-meego":return "小宝影院"
        case "utdeck-meego":return "UTDeck"
        default:return ""
        }
    }
    function icon(pkg){
        switch(pkg){
        case "screenshot-meego":return "file:///opt/screenshot-meego/ui/shot.png"
        case "sail-recorder-meego":return "file:///opt/sail-recorder-meego/ui/sail-recorder.png"
        case "ibaotv-meego":return "file:///opt/ibaotv-native/ibaotv-native-256.png"
        case "utdeck-meego":return "file:///opt/utdeck-meego/utdeck.png"
        case "utdeck-wine-5t":return "file:///home/phablet/n9-shell/icons/meego/icon-l-package-manager-main-view.png"
        default:return "file:///home/phablet/n9-shell/icons/meego/icon-l-ovi-store.png"
        }
    }
    function size(n){return n<1048576?Math.max(1,Math.round(n/1024))+" KiB":(n/1048576).toFixed(1)+" MiB"}
    function status(a){return a.newer?"新版本待上架":a.installed?"已安装":"待上架"}
    function showTab(i){
        typing=false; selected="";group="";tab=i;list.contentY=0
        if(i===2){typing=true;search.forceActiveFocus()}
        if(i===3)Catalog.refresh(false)
    }
    function back(){
        if(typing)typing=false
        else if(selected)selected=""
        else if(group)group=""
        else if(tab===0)home()
    }
    Component.onCompleted:Catalog.refresh(false)
    onGroupChanged:list.contentY=0
    onVisibleChanged: if(!visible)typing=false
    component Label:Text {
        font.family:"Ubuntu";font.pixelSize:23*page.u;color:"#292929";textFormat:Text.PlainText
        verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight
    }
    component Rule: Rectangle {
        width:parent.width;height:page.u;color:"#c9cacb"
        Rectangle{y:parent.height;width:parent.width;height:parent.height;color:"#fff"}
    }
    component Button: Rectangle {
        id:btn
        signal clicked()
        property string label
        property bool blue:true
        anchors.horizontalCenter:parent.horizontalCenter
        width:320*page.u;height:54*page.u;radius:18*page.u
        gradient:Gradient{
            GradientStop{position:0;color:btn.blue?"#389ce9":"#fff"}
            GradientStop{position:0.45;color:btn.blue?"#1183dc":"#fcfcfc"}
            GradientStop{position:1;color:btn.blue?"#0e7ed6":"#eee"}
        }
        border.color:btn.blue?"#248ce2":"#c6c6c6";border.width:2
        Rectangle{anchors.fill:parent;radius:parent.radius;color:"#26000000";visible:hit.pressed}
        Label{anchors.centerIn:parent;text:btn.label;color:btn.blue?"white":"#242424";font.bold:true;font.pixelSize:21*page.u}
        MouseArea{id:hit;anchors.fill:parent;onClicked:btn.clicked()}
    }
    component Line: Rectangle {
        id:row
        property string label
        property string value
        signal clicked()
        width:parent.width;height:65*page.u;color:hit.pressed?"#b9e4f8":"transparent"
        Label{x:20*page.u;height:parent.height;width:parent.width-160*page.u;text:row.label;font.bold:true;font.pixelSize:24*page.u}
        Label{anchors.right:parent.right;anchors.rightMargin:53*page.u;height:parent.height;color:"#666";text:row.value}
        Label{anchors.right:parent.right;anchors.rightMargin:22*page.u;height:parent.height;font.pixelSize:42*page.u;text:"›";color:"black"}
        Rule{anchors.bottom:parent.bottom;x:8*page.u;width:parent.width-2*x}
        MouseArea{id:hit;anchors.fill:parent;onClicked:row.clicked()}
    }
    component Info:Label {
        x:19*page.u;width:parent.width-2*x;color:"#555";wrapMode:Text.Wrap
        font.pixelSize:20*page.u;topPadding:10*page.u;bottomPadding:10*page.u
    }
    Item {
        id:header;width:parent.width;height:80*page.u
        Label{
            visible:!page.searching;x:18*page.u;width:parent.width-2*x;height:parent.height
            text:page.details?page.details.name:page.group||page.titles[page.tab]
            font.pixelSize:40*page.u;font.weight:Font.Light;fontSizeMode:Text.HorizontalFit;minimumPixelSize:55
        }
        Rectangle{
            visible:page.searching;anchors.centerIn:parent;width:parent.width-28*page.u;height:52*page.u
            color:"white";radius:20*page.u;border.width:2*page.u;border.color:page.typing?"#0088ed":"#b1b1b1"
            TextInput{
                id:search;x:16*page.u;width:parent.width-65*page.u;height:parent.height
                font.family:"Ubuntu";font.pixelSize:24*page.u;color:"#292929";verticalAlignment:TextInput.AlignVCenter
                clip:true;maximumLength:60;cursorVisible:page.typing;onTextChanged:list.contentY=0
                Label{anchors.verticalCenter:parent.verticalCenter;color:"#bbb";text:"搜索";visible:!search.text}
                TapHandler{onTapped:{page.typing=true;search.forceActiveFocus()}}
            }
            Image{anchors.right:parent.right;anchors.rightMargin:13*page.u;anchors.verticalCenter:parent.verticalCenter;source:"nav3.png";width:26*page.u;height:width;visible:!search.text}
            Label{anchors.right:parent.right;anchors.rightMargin:15*page.u;height:parent.height;text:"×";font.pixelSize:32*page.u;visible:!!search.text}
            MouseArea{anchors.right:parent.right;width:48*page.u;height:parent.height;onClicked:{if(search.text)search.clear();page.typing=true;search.forceActiveFocus()}}
        }
        Rule{anchors.bottom:parent.bottom}
    }
    Flickable{
        id:list;anchors.top:header.bottom;anchors.bottom:bar.top;width:parent.width;clip:true
        visible:!page.details;contentHeight:body.height+24*page.u
        Column{
            id:body;width:parent.width
            Item{
                visible:page.tab===3 && !page.group;width:parent.width;height:74*page.u
                Button{anchors.verticalCenter:parent.verticalCenter;label:Catalog.busy?"正在检查…":"检查更新";onClicked:Catalog.refresh(true)}
            }
            Line{visible:page.tab===3 && !page.group;label:"更新";value:page.updates.length;onClicked:page.group="更新"}
            Info{
                visible:page.tab===3 && !page.group
                text:(page.dataSet.checked?"上次检查："+Qt.formatDateTime(new Date(page.dataSet.checked*1000),"MM-dd hh:mm"):"随附目录")+"   ·   已安装 "+page.results.length+" 项"
            }
            Repeater{
                model:page.tab===1 && !page.group?page.groups:[]
                delegate:Line{
                    required property string modelData
                    label:modelData;value:page.all.filter(a=>a.category===modelData).length
                    onClicked:page.group=modelData
                }
            }
            Label{
                width:parent.width-32*page.u;x:16*page.u;topPadding:66*page.u
                visible:page.searching && !page.filter
                text:"在 MeeGo Store 中\n搜索应用、游戏\n和更多内容";color:"#a7aaad";font.pixelSize:44*page.u;font.weight:Font.Light
                horizontalAlignment:Text.AlignHCenter;lineHeight:1.25
                MouseArea{anchors.fill:parent;onClicked:page.typing=false}
            }
            Repeater{
                model:page.results
                delegate:Rectangle{
                    id:cell;required property var modelData
                    width:body.width;height:103*page.u;color:hit.pressed?"#b9e4f8":"transparent"
                    Image{x:17*page.u;width:70*page.u;height:width;anchors.verticalCenter:parent.verticalCenter;source:page.icon(cell.modelData.package)}
                    Label{x:104*page.u;y:17*page.u;width:parent.width-227*page.u;font.bold:true;text:cell.modelData.name}
                    Label{x:104*page.u;y:56*page.u;font.pixelSize:18*page.u;color:"#666";text:cell.modelData.category+"  ·  "+page.size(cell.modelData.bytes)}
                    Label{anchors.right:parent.right;anchors.rightMargin:39*page.u;height:parent.height;font.pixelSize:17*page.u;color:"#60676a";text:page.status(cell.modelData)}
                    Label{anchors.right:parent.right;anchors.rightMargin:15*page.u;height:parent.height;font.pixelSize:35*page.u;text:"›"}
                    Rule{x:8*page.u;width:parent.width-2*x;anchors.bottom:parent.bottom}
                    MouseArea{id:hit;anchors.fill:parent;onClicked:{page.typing=false;page.selected=cell.modelData.package;detail.contentY=0}}
                }
            }
            Info{
                visible:!page.results.length && !!page.all.length && ((page.searching && !!page.filter) || page.tab===3)
                text:page.tab===2?"未找到匹配的应用":page.group?"当前目录中没有可更新的应用。":"尚未安装目录中的应用。"
            }
            Info{
                visible:page.tab===0 || !!page.dataSet.warning
                text:page.dataSet.warning || (Catalog.busy?"正在更新目录…":page.dataSet.checked?"目录已验证  ·  "+Qt.formatDateTime(new Date(page.dataSet.checked*1000),"MM-dd hh:mm"):"随附目录")
                horizontalAlignment:Text.AlignHCenter;color:"#676b6d";font.pixelSize:18*page.u
            }
            Button{visible:!!page.dataSet.warning && !Catalog.busy;label:"重试";blue:false;width:205*page.u;onClicked:Catalog.refresh(true)}
        }
    }
    Flickable{
        id:detail;anchors.fill:list;clip:true;visible:!!page.details;contentHeight:card.height+36*page.u
        readonly property var app:page.details || ({package:"",name:"",category:"",version:"",bytes:0,installedBytes:0,description:"",requirements:[]})
        Column{
            id:card;width:parent.width
            Item{
                width:parent.width;height:145*page.u
                Image{width:100*page.u;height:width;x:19*page.u;anchors.verticalCenter:parent.verticalCenter;source:page.icon(detail.app.package)}
                Label{x:137*page.u;y:36*page.u;text:detail.app.category;font.bold:true}
                Label{x:137*page.u;y:80*page.u;text:page.status(detail.app);color:"#555";font.pixelSize:20*page.u}
            }
            Button{visible:!!detail.app.installed && !!page.shortcut(detail.app.package);label:"打开";onClicked:page.launch(page.shortcut(detail.app.package))}
            Item{height:18*page.u;width:1}
            Info{text:detail.app.description;color:"#292929";font.pixelSize:23*page.u}
            Rule{}
            Info{text:"版本："+detail.app.version}
            Info{visible:!!detail.app.installed && detail.app.installed!==detail.app.version;text:"已安装："+(detail.app.installed||"")}
            Info{text:"安装包："+page.size(detail.app.bytes)+"    安装后："+page.size(detail.app.installedBytes)}
            Info{visible:!!detail.app.requirements.length;text:"直接依赖："+detail.app.requirements.join("、")}
            Info{visible:!!detail.app.requiresWine;text:"UTDeck 还需要 Wine 运行库，以上大小未计入依赖。"}
            Info{text:"适用设备：OnePlus 5T，MeeGo v5"}
            Rule{}
            Info{text:"此版本尚未开放下载。已安装的应用仍可使用。"}
        }
    }
    Rectangle{
        id:bar;anchors.bottom:keys.top;width:parent.width;height:page.typing?0:72*page.u;visible:!page.typing
        gradient:Gradient{GradientStop{position:0;color:"#c7c9ca"}GradientStop{position:1;color:"#a3a6a7"}}
        Rectangle{width:parent.width;height:2;color:"#fff"}
        Rectangle{width:parent.width;y:-2;height:2;color:"#828282"}
        Rectangle{
            x:16*page.u;width:48*page.u;height:width;radius:19*page.u;anchors.verticalCenter:parent.verticalCenter
            border.color:"#e4e4e4";border.width:2
            gradient:Gradient{GradientStop{position:0;color:"#eee"}GradientStop{position:1;color:"#a1a1a1"}}
            Image{anchors.centerIn:parent;width:32*page.u;height:width;source:"nav0.png";opacity:page.tab===0 || page.details || page.group?1:0.25}
        }
        MouseArea{width:80*page.u;height:parent.height;onClicked:page.back();Accessible.name:"返回"}
        Repeater{
            model:4
            delegate:Rectangle{
                id:nav;required property int index
                x:(80+100*index)*page.u;width:100*page.u;height:parent.height
                color:hit.pressed?"#66ffffff":page.tab===index?"#4bffffff":"transparent"
                Image{anchors.centerIn:parent;source:"nav"+(nav.index+1)+".png";width:32*page.u;height:width}
                MouseArea{id:hit;anchors.fill:parent;onClicked:page.showTab(nav.index);Accessible.name:page.titles[nav.index]}
            }
        }
    }
    Loader{
        id:keys;active:page.typing;anchors.bottom:parent.bottom;width:parent.width;height:item?item.height:0
        sourceComponent:N9.N9Keyboard{
            implicitHeight:keyHeight*4+candidateHeight+20
            onCommit:function(text){if(text==="\r")page.typing=false;else edit(search,text)}
            onHideRequested:page.typing=false
        }
    }
}
