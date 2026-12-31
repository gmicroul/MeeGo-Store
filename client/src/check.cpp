#include <QCoreApplication>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QDebug>
int main(int argc,char **argv){
    QCoreApplication app(argc,argv);
    QQmlEngine engine;
    int result=0;
    for(int i=1;i<argc;i++){
        QQmlComponent c(&engine,QUrl::fromLocalFile(argv[i]));
        if(!c.isReady()){qWarning()<<c.errorString();result=1;}
        else qInfo()<<argv[i]<<"OK";
    }
    return result;
}
