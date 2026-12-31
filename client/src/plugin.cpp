#include <QQmlExtensionPlugin>
#include <QQmlEngine>
#include <QProcess>
#include <QJsonDocument>
#include <QJsonObject>
#include <QTimer>
#include <QFile>
#include <QRegularExpression>
#include <QSettings>

class Catalog : public QObject {
    Q_OBJECT
    Q_PROPERTY(QVariantMap state READ state NOTIFY changed)
    Q_PROPERTY(bool busy READ busy NOTIFY changed)
    Q_PROPERTY(QString guide READ guide NOTIFY guideChanged)
    Q_PROPERTY(QString proxy READ proxy NOTIFY proxyChanged)
    Q_PROPERTY(QVariantMap operation READ operation NOTIFY progressChanged)
    Q_PROPERTY(bool working READ working NOTIFY progressChanged)
    QSettings settings{"/root/.config/N9/meego-store.ini",QSettings::IniFormat};
    QProcess service;
    QString page,address;
    QVariantMap progress;
    bool active=false;
    void syncGuide(){
        QString next;
        for(const auto &v:{"110","100"}){
            QString path=QString("/opt/meego-guide/Guide%1.qml").arg(v);
            if(QFile::exists(path)){next=QUrl::fromLocalFile(path).toString();break;}
        }
        if(next!=page){page=next;emit guideChanged();}
    }
    void readProgress(){
        while(service.canReadLine()){
            const auto line=QJsonDocument::fromJson(service.readLine()).object();
            if(!line.value("message").isString())continue;
            progress=line.toVariantMap();emit progressChanged();
        }
    }
    void complete(bool ok){
        readProgress();active=false;
        if(progress.isEmpty() || (!ok && progress.value("cancellable").toBool()))
            progress={{"message",QStringLiteral("操作中断，请检查安装状态。")}};
        progress["cancellable"]=false;
        qInfo()<<"Store transaction:"<<ok<<progress.value("message").toString();
        syncGuide();emit progressChanged();refresh(false);
    }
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
        syncGuide();address=settings.value("proxy").toString();
        connect(&service,&QProcess::readyReadStandardOutput,this,&Catalog::readProgress);
        connect(&service,&QProcess::finished,this,[this](int code,QProcess::ExitStatus s){complete(!code && s==QProcess::NormalExit);});
        connect(&service,&QProcess::errorOccurred,this,[this](QProcess::ProcessError e){if(e==QProcess::FailedToStart)complete(false);});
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
    QString guide()const{return page;}
    QString proxy()const{return address;}
    QVariantMap operation()const{return progress;}
    bool working()const{return active;}
    Q_INVOKABLE bool saveProxy(QString value){
        if(active || running)return false;
        value=value.trimmed();
        if(value.startsWith("http://"))value.remove(0,7);
        static const QRegularExpression format("^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?:([0-9]{1,5})$");
        auto port=format.match(value).captured(1).toInt();
        if(!value.isEmpty() && (port<1 || port>65535))return false;
        settings.setValue("proxy",value);settings.sync();
        if(settings.status()!=QSettings::NoError)return false;
        address=value;emit proxyChanged();refresh(true);return true;
    }
    Q_INVOKABLE void cancel(){
        if(!active || !progress.value("cancellable").toBool())return;
        QFile flag("/run/meego-store.cancel");flag.open(QIODevice::WriteOnly|QIODevice::NewOnly);
    }
    Q_INVOKABLE void transact(QString action,QString name,int revision,QString digest,QString installed){
        static const QStringList allowed={"meego-guide","meego-store","ibaotv-meego","sail-recorder-meego",
                                           "screenshot-meego","utdeck-meego","utdeck-wine-5t"};
        if(active || running || !allowed.contains(name))return;
        if(action!="install" && action!="upgrade" && action!="remove")return;
        if(!QRegularExpression("^[a-f0-9]{64}$").match(digest).hasMatch() ||
           !QRegularExpression("^[a-zA-Z0-9.+:~-]{0,100}$").match(installed).hasMatch())return;
        QFile::remove("/run/meego-store.cancel");
        active=true;progress.clear();emit progressChanged();
        service.start("/usr/bin/systemd-run",{"--quiet","--pipe","--wait","--collect","--unit=meego-store-job",
            "--description=MeeGo Store package transaction","--property=PrivateTmp=yes","--property=UMask=0077","--","/usr/bin/python3","-I","-B",
            "/opt/meego-store/transaction.py",action,name,QString::number(revision),digest,
            installed.isEmpty()?QString("-"):installed,address.isEmpty()?QString("-"):address});
    }
    Q_INVOKABLE void refresh(bool force){
        if(running || active)return;
        running=true;emit changed();timeout.start(27000);
        task.start("/usr/bin/setpriv",{"--reuid=phablet","--regid=phablet","--groups=3003","--no-new-privs",
            "/usr/bin/python3","-I","-B","/opt/meego-store/catalog.py",force?"refresh":"open",address});
    }
signals:
    void changed();
    void guideChanged();
    void proxyChanged();
    void progressChanged();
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
