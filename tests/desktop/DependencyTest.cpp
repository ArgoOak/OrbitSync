#include <QDir>
#include <QGuiApplication>
#include <QLibraryInfo>
#include <QQmlComponent>
#include <QQmlEngine>
#include <QQuickItem>
#include <QQuickStyle>
#include <QSqlDatabase>
#include <QSqlError>

#include <memory>

int main(int argc, char* argv[])
{
    QGuiApplication app(argc, argv);
    const auto prefix = QLibraryInfo::path(QLibraryInfo::PrefixPath);
    qInfo() << "Qt" << qVersion() << "from" << prefix;
    if (app.arguments().size() != 2 || QDir(prefix) != QDir(app.arguments().at(1))
        || QLibraryInfo::version() != QVersionNumber::fromString(QT_VERSION_STR))
    {
        qCritical() << "Qt runtime and build kit differ";
        return 1;
    }

    QQuickStyle::setStyle("Basic");
    QQmlEngine engine;
    QQmlComponent component(&engine);
    component.setData("import QtQuick; import QtQuick.Controls; Button {}", QUrl());
    const std::unique_ptr<QObject> button(component.create());
    if (!qobject_cast<QQuickItem*>(button.get()))
    {
        qCritical() << component.errors();
        return 1;
    }

    auto db = QSqlDatabase::addDatabase("QSQLITE");
    db.setDatabaseName(":memory:");
    if (!db.open())
    {
        qCritical() << db.lastError();
        return 1;
    }
    return 0;
}
