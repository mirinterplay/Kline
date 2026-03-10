# Kline Service Starter

完整项目文档请看：

- `/home/paperminer/Kline/docs/PROJECT_GUIDE.md`

快速使用：

```bash
cd /home/paperminer/Kline
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

创建数据库后执行：

```bash
python scripts/create_tables.py
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

接口文档：

- `http://127.0.0.1:8000/docs`

