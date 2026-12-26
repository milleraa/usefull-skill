# usefull-skill

Коллекция навыков для агентов, поддерживающих формат [Agent Skills](https://agentskills.io/specification). Каждый навык лежит в отдельной папке `.agents/skills/`: `README.md` описывает его для пользователя, а `SKILL.md` содержит инструкции для агента.

| Навык | Что делает |
| --- | --- |
| [video-to-notes](.agents/skills/video-to-notes/README.md) | Превращает локальное видео в тематический Markdown-конспект с проверенными стоп-кадрами и таймкодами. |
| [openscad-fdm](.agents/skills/openscad-fdm/README.md) | Проектирует параметрические детали для FDM-печати в OpenSCAD, экспортирует и проверяет STL. |

Установить один навык в свой проект:

```bash
npx skills add milleraa/usefull-skill --skill video-to-notes
# или
npx skills add milleraa/usefull-skill --skill openscad-fdm
```

Для ручной установки скопируйте папку нужного навыка целиком в каталог навыков вашего агента.
