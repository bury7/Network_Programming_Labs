# Lab 1. HTTP requests and public APIs

NBU exchange rates with Postman and `requests`, a rate chart, a Telegram client and a Telegram bot.

## Goal

Learn to work with the HTTP protocol, send requests to public APIs from Postman and Python, and automate Telegram with a user client and a bot.

## Tasks

1. [Easy] Get the NBU exchange rates for the previous week with Postman. API usage example: https://bank.gov.ua/admin_uploads/article/Instr_API_KURS_VAL_data.pdf
2. [Easy] Get the NBU exchange rates for the previous week with the Python `requests` library.
3. [Easy-Medium] Plot the exchange rate changes with `matplotlib`.
4. [Medium] With Python and `telethon` (https://docs.telethon.dev/en/stable/index.html):
   - get the list of users of any chat or channel;
   - send a message to a contact directly or publish a message in a chat or channel.
5. [Hard] Based on the Telegram Bot API and the example (https://gitlab.com/Athamaxy/telegram-bot-tutorial/-/blob/main/TutorialBot.py), create a bot that supports the `menu`, `whisper` and `scream` commands.

## Project structure

| File | Task | Purpose |
|---|---|---|
| [nbu.postman_collection.json](nbu.postman_collection.json) | 1 | Postman request for the NBU rates over the last 7 days |
| [rates.py](rates.py) | 2 | Prints the NBU rates for the last 7 days |
| [chart.py](chart.py) | 3 | Plots the rates, one chart per currency |
| [telegram_client.py](telegram_client.py) | 4 | Lists chat members and sends messages as your account |
| [bot.py](bot.py) | 5 | Telegram bot with `/menu`, `/scream` and `/whisper` |
| [evidence/postman.txt](evidence/postman.txt) | 1 | Postman response with the USD rates for 01.12–07.12.2026 |
| [evidence/rates.txt](evidence/rates.txt) | 2 | Output of `lab_1.rates USD EUR` |
| [evidence/telegram.txt](evidence/telegram.txt) | 4 | Members of a test group and a message sent to it |
| [evidence/bot.txt](evidence/bot.txt) | 5 | Chat with the bot and the bot console log |

## Progress

Every command runs from the repository root. The dependencies are installed once, and `.env` is created from the template (`-n` keeps an existing file):

```bash
uv sync
cp -n .env.example .env
```

### Task 1. Postman

`lab_1/nbu.postman_collection.json` is imported in Postman (**Import** → choose the file) and sent with **Send**. A pre-request script fills in the last 7 days. The `currency` collection variable (for example `eur`) picks another currency.

The response ([postman.txt](evidence/postman.txt)) is a list of 7 days:

```text
Status: 200 OK

[
    {
        "exchangedate": "01.12.2026",
        "r030": 840,
        "cc": "USD",
        "txt": "Долар США",
        "enname": "US Dollar",
        "rate": 45.0744,
        ...
```

### Task 2. Rates with `requests`

```bash
uv run python -m lab_1.rates
uv run python -m lab_1.rates USD EUR GBP
```

Output ([rates.txt](evidence/rates.txt)):

```text
NBU exchange rates from 01.12.2026 to 07.12.2026

USD to UAH
--------------------
01.12.2026   45.0744
02.12.2026   45.1173
...
07.12.2026   45.1116
```

### Task 3. Chart

```bash
uv run python -m lab_1.chart
uv run python -m lab_1.chart USD EUR GBP
```

The chart opens in a window, one plot per currency.

### Task 4. Telethon client

The client needs `TELEGRAM_API_ID` and `TELEGRAM_API_HASH` in `.env`, taken from https://my.telegram.org → **API development tools**. The first run asks for the phone number and the login code and saves the session to `lab_1/telegram.session`.

```bash
uv run python -m lab_1.telegram_client participants @group_username
uv run python -m lab_1.telegram_client send @username "Hello from Telethon"
uv run python -m lab_1.telegram_client send me "Saved for later"
```

Members of a channel are visible only to its admins; members of a group are visible to everyone in it. The run on a test group ([telegram.txt](evidence/telegram.txt)):

```text
$ uv run python -m lab_1.telegram_client participants @network_labs_test_123
ID             Username                         Name
9208582644     @network_labs_bot                Network Labs Bot
<hidden>       -                                bury

$ uv run python -m lab_1.telegram_client send @network_labs_test_123 "Hello from Telethon"
Message 5 sent to @network_labs_test_123.
```

### Task 5. Bot

The running instance is [@network_labs_bot](https://t.me/network_labs_bot); it answers while `bot.py` is running. Your own bot is created with [@BotFather](https://t.me/BotFather) (`/newbot`), and the token it sends goes into `.env` as `TELEGRAM_BOT_TOKEN`.

```bash
uv run python -m lab_1.bot
```

The bot prints `Application started` and logs every message it gets; Ctrl+C stops it. In Telegram the bot is opened at `t.me/<bot username>` and started with **Start**. Service messages in groups (a member joined, the group was upgraded) are not repeated.

For the **Menu** button with the commands next to the message field, `/setcommands` is sent to BotFather once, the bot is picked and this list is pasted:

```text
start - Start the bot
help - Show the available commands
menu - Show a menu with inline buttons
scream - Repeat your messages in upper case
whisper - Repeat your messages unchanged
stop - Stop repeating your messages until /start
```

| Command    | Action                                                            |
|------------|-------------------------------------------------------------------|
| `/start`   | Lists the commands and resumes repeating after `/stop`.           |
| `/help`    | Lists the commands.                                               |
| `/menu`    | Sends a two-page menu: **Next** and **Back** switch the pages.    |
| `/scream`  | Repeats every text message in upper case (only in this chat).     |
| `/whisper` | Repeats messages unchanged again.                                 |
| `/stop`    | Stops repeating messages in this chat until `/start`.             |
| any text   | Repeated back to you.                                             |

Part of the chat ([bot.txt](evidence/bot.txt)):

```text
[12/7/26 12:09 PM] bury: hello
[12/7/26 12:09 PM] Network Labs Bot: hello
...
[12/7/26 12:10 PM] bury: /scream
[12/7/26 12:10 PM] Network Labs Bot: SCREAM MODE ON. SEND ME SOMETHING!
[12/7/26 12:10 PM] bury: hello
[12/7/26 12:10 PM] Network Labs Bot: HELLO
[12/7/26 12:10 PM] bury: /whisper
[12/7/26 12:10 PM] Network Labs Bot: whisper mode on, I will repeat messages as they are
[12/7/26 12:10 PM] bury: hello
[12/7/26 12:10 PM] Network Labs Bot: hello
```

## Conclusions

The same NBU API was queried from Postman and from Python, and the data was turned into a chart with `matplotlib`. Telethon works as a regular Telegram account, so it can read group members and send messages, while the Bot API gives a separate bot account that reacts to commands and keeps a mode per chat. Secrets and the Telegram session stay in files ignored by Git.
