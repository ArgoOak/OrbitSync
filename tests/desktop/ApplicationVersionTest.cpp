#include <OrbitSync/Core/BuildInfo.hpp>

#include <QCoreApplication>
#include <QFile>
#include <QSignalSpy>
#include <QTest>

class ApplicationVersionTest final : public QObject
{
    Q_OBJECT

  private slots:
    void matchesSource()
    {
        QFile source(QStringLiteral("VERSION"));
        QVERIFY(source.open(QIODevice::ReadOnly));
        const auto expected = QString::fromUtf8(source.readAll().trimmed());
        const auto version = OrbitSync::Core::version();
        const auto actual =
            QString::fromUtf8(version.data(), static_cast<qsizetype>(version.size()));

        QCoreApplication::setApplicationVersion(QStringLiteral("unset"));
        QSignalSpy changed(QCoreApplication::instance(),
                           &QCoreApplication::applicationVersionChanged);
        QVERIFY(changed.isValid());
        QCoreApplication::setApplicationVersion(actual);
        QCOMPARE(changed.count(), 1);
        QCOMPARE(QCoreApplication::applicationVersion(), expected);
    }
};

QTEST_GUILESS_MAIN(ApplicationVersionTest)
#include "ApplicationVersionTest.moc"
