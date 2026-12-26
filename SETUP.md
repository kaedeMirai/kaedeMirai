# GitHub Singularity

Анимированная процедурная иллюстрация чёрной дыры для GitHub Profile README.
Никаких внешних сервисов, CDN, JavaScript на странице профиля или отдельного сервера.

## Установка

1. Распакуй архив прямо в папку своего существующего репозитория `USERNAME/USERNAME`.
   Если в репозитории есть старый README, сохрани его копию или вставь HTML из нового README вручную.
2. Добавь файлы и отправь коммит:

   ```bash
   git add README.md SETUP.md singularity.py requirements.txt .github/workflows/singularity.yml assets/singularity.gif tests .gitignore
   git commit -m "Add GitHub Singularity"
   git push
   ```

3. В GitHub открой **Actions → Update Singularity → Run workflow** и запусти workflow на основной ветке.
4. GIF автоматически обновляется каждый день в 00:23 UTC (05:23 по Екатеринбургу); GitHub может задержать запуск.
   Если число коммитов не изменилось, новый коммит не создаётся.

Имя пользователя определяется автоматически по владельцу репозитория. Демо в архиве создано с 65 условными коммитами.
Первый успешный запуск заменит его на реальную статистику.

## Доступ к статистике

По умолчанию используется встроенный GITHUB_TOKEN. Запрашивается GitHub GraphQL
`user.contributionsCollection.totalCommitContributions` за последние 30 суток.
Это именно учитываемые GitHub commit contributions, не общее число зелёных клеток
(issues, PR и reviews не входят в этот показатель). GitHub может не учитывать часть коммитов.

Если API отвечает `Resource not accessible by integration` или данных недостаточно:
1. Создай classic Personal Access Token с минимально необходимым доступом (для чтения публичной
   статистики обычно достаточно read:user; не выдавай доступ к приватным репозиториям без необходимости).
2. В репозитории открой Settings → Secrets and variables → Actions → New repository secret.
3. Назови секрет `SINGULARITY_TOKEN` и вставь токен. Запусти workflow ещё раз.

Токен хранится только в GitHub Secrets, не в коде. Ошибка API прерывает запуск, сохраняя прежнюю GIF.
При включении доступа к непубличным данным число частных коммитов может косвенно отразиться в яркости публичной GIF.

## Локальный запуск

```bash
python -m pip install -r requirements.txt
python singularity.py --commits 65
python singularity.py --commits 0 --output quiet.gif
python singularity.py --commits 180 --output active.gif
```

С реальными данными: установи переменную окружения SINGULARITY_TOKEN и выполни
`python singularity.py --username YOUR_USERNAME`.

## Как это работает

- Активность: log(1 + commits) / log(181), ограниченная диапазоном 0..1.
- Количество частиц: 220..1120, с увеличением интенсивности диска и частиц.
- Кольцо, турбулентность и проекция диска рассчитываются процедурно с NumPy.
- Целочисленные частоты обеспечивают периодическое движение; GIF повторяется бесконечно.
- Размер: 900×340, 72 кадра, 20 FPS, 3.6 секунды. Настраивается параметрами CLI.
- Это художественная модель гравитационного линзирования, а не физически точный решатель ОТО.

Для исходников и настроек GitHub см. https://docs.github.com/en/graphql/reference/users
и https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax.

## Ограничения

Запланированные GitHub Actions в публичных репозиториях могут отключаться
после 60 дней отсутствия активности. При блокировке push защитой основной ветки
нужно разрешить workflow обновлять файл или использовать отдельную ветку для GIF.
GitHub может некоторое время кэшировать изображение профиля.

Проверки: `python -m unittest discover -s tests -v`.
