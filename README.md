# LG webOS TV Overlay

A transparent overlay for LG webOS TVs that renders **text, images, MJPEG video and full
web pages on top of live TV and HDMI input**, driven from Home Assistant.

The project has two parts:

| Folder | What it is |
|---|---|
| [`overlay-app/`](overlay-app) | The webOS app (`com.ha.tvoverlay`) and its IPK builder |
| [`ha-tv-overlay/`](ha-tv-overlay) | The Home Assistant integration that installs the app over SSH |

```text
LG webOS TV Overlay/
├── overlay-app/
│   ├── com.ha.tvoverlay/     appinfo.json, index.html, icon.png
│   └── build_ipk.py          builds the IPK into the integration folder
└── ha-tv-overlay/            Home Assistant integration (HACS / Marketplace)
    ├── custom_components/ha_tv_overlay/
    └── docs/doorbell.png     screenshot used in the docs
```

## How it works

The app is a normal webOS application with `defaultWindowType: "overlay"` and a transparent
background. Instead of taking over the screen it draws a small rounded card above whatever is
playing — live TV, an HDMI source, or an LG app — and closes itself after a timeout.

Home Assistant starts it with `webostv.command` and passes the content as launch parameters.

![Doorbell camera shown over live TV](ha-tv-overlay/docs/doorbell.png)

## Quick start

1. **Install the integration.** Copy `ha-tv-overlay/custom_components/ha_tv_overlay` into
   `<config>/custom_components/` and restart Home Assistant
   (or add `ha-tv-overlay/` as a custom HACS repository of type *Integration*).
2. **Add the TV.** Settings → Devices & Services → Add Integration →
   *LG webOS TV Overlay Installer*. Enter the TV's address and SSH credentials.
   The integration checks the connection, confirms the session is `root`, and only then
   uploads and installs the IPK — so a green setup means the app is really on the TV.
3. **Show something.** Call the app from an automation or script.

## Doorbell example

The screenshot above is produced by exactly this action, triggered by a doorbell event:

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

The same thing pinned to a concrete entity — this is the variant verified against a real
doorbell (the screenshot above is its output):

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
            http://homeassistant.local:8123{{ state_attr('camera.doorbell_repeater_b8b7', 'entity_picture')
            | replace('camera_proxy', 'camera_proxy_stream') }}
```

Two details matter here:

* `entity_picture` carries a **short-lived signed token**. Build the URL at call time with a
  template (as above) instead of copying it once.
* Home Assistant already serves the stream as
  `multipart/x-mixed-replace; boundary=--frameboundary`, which the browser inside the app
  renders natively in an `<img>` tag.

## Overlay parameters

| Parameter | Description |
|---|---|
| `text` / `message` | Text to show |
| `image` | Still image, `http://` URL |
| `mjpeg` / `stream` | `multipart/x-mixed-replace` stream (JPEG frames) |
| `url` / `page` | Open a whole page instead of a card |
| `position` | `top-left`, `top-center`, `top-right`, `middle-left`, `center`, `middle-right`, `bottom-left`, `bottom-center`, `bottom-right` |
| `x`, `y` | Exact position in percent of the screen; the card is centred on it |
| `duration` | Auto-close timeout in milliseconds (default `10000`) |

## Build the IPK

```bash
python overlay-app/build_ipk.py
```

The package is written straight to
`ha-tv-overlay/custom_components/ha_tv_overlay/com.ha.tvoverlay.ipk`, which is the file the
integration uploads. Intermediate tarballs are built in memory, so nothing else is left behind.

## Requirements

* LG webOS TV with **root** and SSH enabled.
* Home Assistant 2024.6 or newer.
* The TV must be reachable from Home Assistant over SSH (port 22).

## Notes

* No address, login or password is hardcoded anywhere: everything comes from the config
  flow. The default username field is pre-filled with `root`, because that is the only
  interactive user on webOS.
* The SSH password is stored by Home Assistant in `.storage/core.config_entries`, as for any
  integration with credentials. Use a dedicated device password, or ask for key-based auth.
* The overlay window closes itself on the `duration` timeout, or immediately on the remote's
  BACK button.

---

# LG webOS TV Overlay — по-русски

Прозрачный оверлей для телевизоров LG webOS: показывает **текст, картинки, MJPEG-видео и целые
веб-страницы поверх эфира и HDMI**, управляется из Home Assistant.

В проекте две части: приложение для ТВ (`overlay-app/`) и интеграция Home Assistant
(`ha-tv-overlay/`), которая ставит это приложение по SSH.

## Как это работает

Приложение — обычное webOS-приложение с `defaultWindowType: "overlay"` и прозрачным фоном.
Оно не занимает экран, а рисует небольшую карточку поверх того, что идёт сейчас — эфира,
HDMI-входа или приложения LG — и закрывается по таймауту.

Home Assistant запускает его через `webostv.command`, передавая содержимое параметрами запуска.

![Камера звонка поверх эфира](ha-tv-overlay/docs/doorbell.png)

## Быстрый старт

1. **Поставить интеграцию.** Скопировать `ha-tv-overlay/custom_components/ha_tv_overlay` в
   `<config>/custom_components/` и перезапустить Home Assistant (либо добавить `ha-tv-overlay/`
   как custom-репозиторий HACS типа *Integration*).
2. **Добавить телевизор.** Настройки → Устройства и службы → Добавить интеграцию →
   *LG webOS TV Overlay Installer*. Ввести адрес и SSH-доступ. Интеграция проверит соединение,
   убедится что сессия `root`, и только потом загрузит и установит IPK — то есть успешная
   настройка означает, что приложение действительно стоит на телевизоре.
3. **Показать что-нибудь.** Вызвать приложение из автоматизации или скрипта.

## Пример: звонок в дверь

Скриншот выше получен ровно этим действием по событию звонка:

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

Тот же пример с явно указанной сущностью — именно этот вариант проверен на реальном звонке
(скриншот выше снят с него):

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
            http://homeassistant.local:8123{{ state_attr('camera.doorbell_repeater_b8b7', 'entity_picture')
            | replace('camera_proxy', 'camera_proxy_stream') }}
```

Два важных момента:

* `entity_picture` содержит **короткоживущий подписанный токен**. URL нужно собирать шаблоном
  в момент вызова (как выше), а не сохранять один раз — иначе через несколько минут получите
  `403` и пустую картинку.
* Home Assistant отдаёт поток как `multipart/x-mixed-replace; boundary=--frameboundary`,
  а браузер внутри приложения показывает его нативно через `<img>`.

## Параметры оверлея

| Параметр | Назначение |
|---|---|
| `text` / `message` | текст |
| `image` | статичная картинка, `http://` |
| `mjpeg` / `stream` | поток `multipart/x-mixed-replace` (кадры JPEG) |
| `url` / `page` | открыть страницу целиком вместо карточки |
| `position` | `top-left`, `top-center`, `top-right`, `middle-left`, `center`, `middle-right`, `bottom-left`, `bottom-center`, `bottom-right` |
| `x`, `y` | точные координаты в процентах, карточка центрируется по ним |
| `duration` | таймаут автоскрытия в миллисекундах (по умолчанию `10000`) |

## Сборка IPK

```bash
python overlay-app/build_ipk.py
```

Пакет сразу пишется в `ha-tv-overlay/custom_components/ha_tv_overlay/com.ha.tvoverlay.ipk` —
именно этот файл загружает интеграция. Промежуточные архивы собираются в памяти и на диск
не попадают.

## Требования

* LG webOS TV с **root** и включённым SSH.
* Home Assistant 2024.6 или новее.
* Телевизор должен быть доступен из Home Assistant по SSH (порт 22).

## Замечания

* Ни адрес, ни логин, ни пароль в коде не зашиты — всё вводится в конфиг-флоу. Поле
  пользователя по умолчанию заполнено `root`, потому что это единственный интерактивный
  пользователь в webOS.
* Пароль SSH Home Assistant хранит в `.storage/core.config_entries`, как и любая интеграция
  с учётными данными. Лучше отдельный пароль для устройства — или запросить вход по ключу.
* Окно закрывается само по `duration` или сразу по кнопке BACK на пульте.
