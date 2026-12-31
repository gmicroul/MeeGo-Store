#include <QQmlExtensionPlugin>
#include <QQmlEngine>
#include <QProcess>
#include <QJsonDocument>
#include <QJsonObject>
#include <QTimer>

class Catalog : public QObject {
    Q_OBJECT
    Q_PROPERTY(QVariantMap state READ state NOTIFY changed)
    Q_PROPERTY(bool busy READ busy NOTIFY changed)
    QProcess task;
    QTimer timeout;
    QVariantMap info;
    bool running=false;
    void receive(){
        while(task.canReadLine()){
            const auto data=QJsonDocument::fromJson(task.readLine()).object();
            if(!data.value("rows").isArray())continue;
            info=data.toVariantMap();
            qInfo()<<"MeeGo Store:"<<info.value("source").toString()<<info.value("revision").toInt();
            emit changed();
        }
    }
    void finish(bool ok){
        timeout.stop();running=false;
        if(!ok || info.isEmpty())info["warning"]=QStringLiteral("暂时无法读取目录，请重试。");
        emit changed();
    }
public:
    Catalog(){
        QProcessEnvironment env;
        env.insert("PATH","/usr/bin:/bin");env.insert("HOME","/home/phablet");env.insert("LANG","C.UTF-8");
        task.setProcessEnvironment(env);
        timeout.setSingleShot(true);
        connect(&timeout,&QTimer::timeout,&task,&QProcess::kill);
        connect(&task,&QProcess::readyReadStandardOutput,this,&Catalog::receive);
        connect(&task,&QProcess::finished,this,[this](int code,QProcess::ExitStatus status){
            receive();finish(!code && status==QProcess::NormalExit);
        });
        connect(&task,&QProcess::errorOccurred,this,[this](QProcess::ProcessError e){
            if(e==QProcess::FailedToStart)finish(false);
        });
    }
    QVariantMap state()const{return info;}
    bool busy()const{return running;}
    Q_INVOKABLE void refresh(bool force){
        if(running)return;
        running=true;emit changed();timeout.start(27000);
        task.start("/usr/bin/setpriv",{"--reuid=phablet","--regid=phablet","--init-groups","--no-new-privs",
            "/usr/bin/python3","-I","-B","/opt/meego-store/catalog.py",force?"refresh":"open"});
    }
signals:
    void changed();
};
class Plugin : public QQmlExtensionPlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)
public:
    void registerTypes(const char *uri)override{
        qmlRegisterSingletonType<Catalog>(uri,1,0,"Catalog",[](QQmlEngine*,QJSEngine*)->QObject*{return new Catalog;});
    }
};
#include "plugin.moc"
