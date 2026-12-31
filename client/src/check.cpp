#include <QCoreApplication>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QDebug>
#include <QTimer>
#include <memory>
int main(int argc,char **argv){
    QCoreApplication app(argc,argv);
    QQmlEngine engine;
    if(argc==3 && QByteArray(argv[1])=="--watch"){
        QQmlComponent model(&engine,QUrl::fromLocalFile(argv[2]));
        std::unique_ptr<QObject> object(model.create());
        if(!object){qWarning()<<model.errorString();return 1;}
        QTimer::singleShot(90000,&app,&QCoreApplication::quit);
        return app.exec();
    }
    int result=0;
    for(int i=1;i<argc;i++){
        QQmlComponent c(&engine,QUrl::fromLocalFile(argv[i]));
        if(!c.isReady()){qWarning()<<c.errorString();result=1;}
        else qInfo()<<argv[i]<<"OK";
    }
    return result;
}
