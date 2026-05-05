#!/usr/bin/env bash
set -euo pipefail
cd /mnt/d/bot_vibe

printf 'Вставь BOT_TOKEN от BotFather: '
stty -echo
read -r BOT_TOKEN
stty echo
printf '\n'

printf 'Вставь ADMIN_CHAT_ID админ-группы, если уже знаешь. Если не знаешь, нажми Enter: '
read -r ADMIN_CHAT_ID
if [ -z "${ADMIN_CHAT_ID}" ]; then
  ADMIN_CHAT_ID=0
fi

cat > .env <<ENV
BOT_TOKEN=${BOT_TOKEN}
ADMIN_CHAT_ID=${ADMIN_CHAT_ID}
DATABASE_URL=postgresql://bot_vibe:bot_vibe@127.0.0.1:5432/bot_vibe
DEFAULT_START_TIME=14:00
DEFAULT_END_TIME=19:00
DEFAULT_STEP_MINUTES=10
ENV

chmod 600 .env

echo 'Файл .env создан. Токен не показан и не будет загружен в GitHub.'
