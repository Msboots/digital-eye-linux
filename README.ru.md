# DIGITAL EYE · Linux

![Демонстрация](docs/demo.gif)

Живой цифровой глаз для Linux Mint / Cinnamon (X11), который моргает, следит за курсором и, если мышь не движется две секунды, начинает смотреть по сторонам. Зелёный цифровой дождь, красный зрачок, четыре маски. Отдельная миниатюра без фонового дождя добавляется как десклет.

## Установка
```bash
curl -fsSL https://github.com/Msboots/digital-eye-linux/releases/download/v1.0.0/install-online.sh | bash
```
Установщик проверяет SHA-256 архива. Sudo нужен только для недостающих зависимостей. Поддержка: Linux Mint/Ubuntu Cinnamon на X11, OpenGL 3.3, GTK 3. Wayland пока не поддерживается.

Настройки: меню приложений → **Digital Eye — настройки**, либо `~/.local/bin/digital-eye settings`. Mini: правый клик по рабочему столу → Десклеты → Digital Eye Mini → Добавить. Большой глаз и Mini независимы.

Команды:
```bash
~/.local/bin/digital-eye toggle
~/.local/bin/digital-eye stop
~/.local/bin/digital-eye start
~/.local/bin/digital-eye uninstall
```
Автозапуск по желанию: добавьте `--autostart` при запуске install.sh. Параметры `--no-deps`, `--no-start` доступны для ручной установки. Горячие клавиши можно назначить в Cinnamon; существующие сочетания установщик не меняет.

Гифка записана с настоящего шейдера в тестовом окне с искусственным курсором. Оригинальный MIT-шейдер: daniil43ru ([источник](https://github.com/SimonSchubert/omarchy-widgets/tree/main/faces/daniil43ru/digital-eye)). Лицензии и указание авторства: [LICENSE](LICENSE), [NOTICE](NOTICE), [OFL](OFL-JetBrainsMono.txt).
