module.exports = {
  apps: [
    {
      name: 'tradingagents-tele',
      script: '.venv/bin/python',
      args: 'bot.py',
      cwd: '.',
      autorestart: true
    }
  ]
};
