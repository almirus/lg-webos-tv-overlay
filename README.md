# LG webOS TV Overlay — Home Assistant integration

Installs the transparent overlay app `com.ha.tvoverlay` on a **rooted** LG webOS TV.

The integration asks for the TV address and SSH credentials, **verifies the connection**
(including that the session really is `root` and that `luna-send` exists), and only then
uploads the IPK over SFTP and installs it through `com.webos.appInstallService/dev/install`.
A successful setup therefore means the app is actually on the TV, not merely that the
password was accepted.

![Doorbell camera shown over live TV](docs/doorbell.png)

## Repository layout

```text
custom_components/ha_tv_overlay/   the integration (what the Marketplace installs)
docs/doorbell.png                  screenshot used in this README
overlay-app/                       webOS app sources + the IPK builder
```

The integration ships `com.ha.tvoverlay.ipk` inside its own folder and uploads exactly that
file, so the app needs no separate download.

## Requirements

* LG webOS TV with **root** and working SSH (port 22, user `root`).
* Home Assistant 2024.6 or newer.
* Home Assistant must reach the TV over SSH.

## Installation

### Manual

Copy `custom_components/ha_tv_overlay` into `<config>/custom_components/` and restart
Home Assistant.

### HACS / Marketplace

Add this repository as a custom repository of type **Integration**, install
*LG webOS TV Overlay*, then restart Home Assistant.

## Setup

**Settings → Devices & Services → Add Integration → “LG webOS TV Overlay Installer”**

| Field | Value |
|---|---|
| Host | TV address, e.g. `192.168.1.50` |
| Port | `22` |
| Username | `root` |
| Password | the TV's root password |

What happens when you submit:

1. SSH connection (paramiko, no agent, no keys);
2. `id -u` → must return `0`, otherwise *“the session is not root”*;
3. `command -v luna-send` → otherwise *“this is not a webOS TV”*;
4. SFTP upload of `com.ha.tvoverlay.ipk` to `/media/developer/tmp/`;
5. `luna-send luna://com.webos.appInstallService/dev/install`;
6. check that the app directory appeared.

Each failure has its own message, and no config entry is created unless every step passed.

| Error | Meaning |
|---|---|
| `cannot_connect` | no SSH to the given address/port |
| `invalid_auth` | wrong username or password |
| `not_root` | SSH works, but the session is not root |
| `no_luna` | SSH works, but `luna-send` is missing — not a webOS TV |
| `install_failed` | the IPK did not install or did not appear afterwards |

## Usage

Show a notification over live TV or HDMI:

```yaml
action: webostv.command
target:
  entity_id: media_player.lg_tv
data:
  command: system.launcher/open
  payload:
    id: com.ha.tvoverlay
    params:
      text: "Door opened"
      image: "http://homeassistant.local:8123/local/door.png"
      position: top-right
      duration: 8000
```

| Parameter | Description |
|---|---|
| `text` / `message` | text |
| `image` | still image, `http://` URL |
| `mjpeg` / `stream` | `multipart/x-mixed-replace` stream (JPEG) |
| `url` / `page` | open a whole page instead of a card |
| `position` | `top-left`, `top-center`, `top-right`, `middle-left`, `center`, `middle-right`, `bottom-left`, `bottom-center`, `bottom-right` |
| `x`, `y` | exact position in percent; the card is centred on it |
| `width`, `height` | size of the image/stream in **pixels** (a bare number) or any CSS length (`800px`, `60vw`, `auto`); without them the media is capped at 68% of the screen width |
| `duration` | auto-close timeout in ms (default `10000`) |

### Doorbell camera

```yaml
actions:
  - action: webostv.command
    target:
      entity_id: media_player.lg_tv
    data:
      command: system.launcher/open
      payload:
        id: com.ha.tvoverlay
        params:
          text: "Doorbell"
          position: center
          duration: 45000
          mjpeg: >-
            http://homeassistant.local:8123{{ state_attr('camera.doorbell', 'entity_picture')
            | replace('camera_proxy', 'camera_proxy_stream') }}
```


The `entity_picture` token is **short-lived and signed** — build the URL at call time, as
above, instead of copying it once.

## Reinstall service

After updating the bundled IPK:

```yaml
action: ha_tv_overlay.reinstall
data:
  entry_id: 01J8Z6X9K3Q2W7V5   # optional, otherwise every configured TV
```

## Building the IPK

```bash
python overlay-app/build_ipk.py
```

The package is written straight to `custom_components/ha_tv_overlay/com.ha.tvoverlay.ipk`,
which is the file the integration uploads. Paths are derived from the script's own location,
so it works from any directory and on any OS.

## Notes

* Nothing is hardcoded: address, login and password all come from the config flow. The
  username field is pre-filled with `root` because that is the only interactive user on webOS.
* The password is stored by Home Assistant in `.storage/core.config_entries`, as for any
  integration with credentials.

---

# LG webOS TV Overlay — по-русски

Интеграция ставит прозрачное приложение-оверлей `com.ha.tvoverlay` на **рутованный**
LG webOS TV.

Она спрашивает адрес и SSH-доступ, **проверяет соединение** (в том числе что сессия
действительно `root` и что на ТВ есть `luna-send`), и только после этого загружает IPK по
SFTP и ставит его через `com.webos.appInstallService/dev/install`. То есть успешная настройка
означает, что приложение реально установлено, а не просто что пароль подошёл.

![Камера звонка поверх эфира](docs/doorbell.png)

## Структура репозитория

```text
custom_components/ha_tv_overlay/   интеграция (её и ставит Marketplace)
docs/doorbell.png                  скриншот для этого README
overlay-app/                       исходники webOS-приложения и сборщик IPK
```

IPK `com.ha.tvoverlay.ipk` лежит внутри папки интеграции, и она загружает именно этот файл —
отдельно скачивать приложение не нужно.

## Требования

* LG webOS TV с **root** и работающим SSH (порт 22, пользователь `root`).
* Home Assistant 2024.6 или новее.
* Home Assistant должен достучаться до ТВ по SSH.

## Установка

**Вручную:** скопировать `custom_components/ha_tv_overlay` в `<config>/custom_components/`
и перезапустить Home Assistant.

**Через HACS / Marketplace:** добавить репозиторий как custom типа **Integration**,
установить *LG webOS TV Overlay*, перезапустить Home Assistant.

## Настройка

**Настройки → Устройства и службы → Добавить интеграцию → «LG webOS TV Overlay Installer»**

| Поле | Значение |
|---|---|
| Host | адрес ТВ, например `192.168.1.50` |
| Port | `22` |
| Username | `root` |
| Password | пароль root на телевизоре |

Что происходит при сохранении:

1. SSH-подключение (paramiko, без агентов и ключей);
2. `id -u` → должен вернуть `0`, иначе «сессия не от root»;
3. `command -v luna-send` → иначе «это не webOS»;
4. загрузка `com.ha.tvoverlay.ipk` в `/media/developer/tmp/` по SFTP;
5. `luna-send luna://com.webos.appInstallService/dev/install`;
6. проверка, что каталог приложения появился.

У каждой ошибки свой текст, и запись создаётся только если прошли все шаги.

| Ошибка | Что значит |
|---|---|
| `cannot_connect` | нет SSH по указанному адресу/порту |
| `invalid_auth` | неверный логин или пароль |
| `not_root` | SSH работает, но сессия не root |
| `no_luna` | SSH работает, но `luna-send` не найден — это не webOS |
| `install_failed` | IPK не установился или не появился после установки |

## Использование

Показать уведомление поверх эфира или HDMI:

```yaml
action: webostv.command
target:
  entity_id: media_player.lg_tv
data:
  command: system.launcher/open
  payload:
    id: com.ha.tvoverlay
    params:
      text: "Дверь открыта"
      image: "http://homeassistant.local:8123/local/door.png"
      position: top-right
      duration: 8000
```

| Параметр | Назначение |
|---|---|
| `text` / `message` | текст |
| `image` | статичная картинка, `http://` |
| `mjpeg` / `stream` | поток `multipart/x-mixed-replace` (JPEG) |
| `url` / `page` | открыть страницу целиком вместо карточки |
| `position` | `top-left`, `top-center`, `top-right`, `middle-left`, `center`, `middle-right`, `bottom-left`, `bottom-center`, `bottom-right` |
| `x`, `y` | точные координаты в процентах, карточка центрируется по ним |
| `width`, `height` | размер картинки/потока в **пикселях** (просто число) или любая CSS-длина (`800px`, `60vw`, `auto`); без них медиа ограничено 68% ширины экрана |
| `duration` | таймаут автоскрытия, мс (по умолчанию `10000`) |

### Камера звонка

```yaml
actions:
  - action: webostv.command
    target:
      entity_id: media_player.lg_tv
    data:
      command: system.launcher/open
      payload:
        id: com.ha.tvoverlay
        params:
          text: "Звонок в дверь"
          position: center
          duration: 45000
          mjpeg: >-
            http://homeassistant.local:8123{{ state_attr('camera.doorbell', 'entity_picture')
            | replace('camera_proxy', 'camera_proxy_stream') }}
```


Токен в `entity_picture` — **короткоживущий и подписанный**, поэтому URL собирается шаблоном
в момент вызова, а не сохраняется один раз.

## Сервис переустановки

После обновления IPK в интеграции:

```yaml
action: ha_tv_overlay.reinstall
data:
  entry_id: 01J8Z6X9K3Q2W7V5   # необязательно, иначе все настроенные ТВ
```

## Сборка IPK

```bash
python overlay-app/build_ipk.py
```

Пакет сразу пишется в `custom_components/ha_tv_overlay/com.ha.tvoverlay.ipk` — именно его
загружает интеграция. Пути берутся от расположения самого скрипта, поэтому сборка работает
из любого каталога и на любой ОС.

## Замечания

* В коде ничего не зашито: адрес, логин и пароль берутся из конфиг-флоу. Поле пользователя
  предзаполнено `root`, потому что это единственный интерактивный пользователь в webOS.
* Пароль Home Assistant хранит в `.storage/core.config_entries`, как и любая интеграция
  с учётными данными.
