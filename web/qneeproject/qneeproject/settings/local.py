from .base import *
import environ

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

env = environ.Env()
envpath = BASE_DIR / '.env' #/var/www/app1/web/qneeproject/.env'

# .env ファイルが存在する場合のみ読み込む
if Path(envpath).exists():
  env.read_env(str(envpath))
  print(f'Loaded environment variables from: {envpath}')
else:
  print(f'envpathの指定先がありません！')
  
# 1. 【超重要】django-environ を完全にバイパスして値を確定させる
# OSの環境変数、または .env から直接 Python で値を引き抜きます
SECRET_KEY = os.environ.get('SECRET_KEY')
# 2. それでも見つからない（.envが読めていない）場合の最終防衛策
if not SECRET_KEY: SECRET_KEY = 'django-insecure-fallback-dev-key'


STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

MEDIA_URL = '/media/'              # 240414 追加　本人確認や請求書の画像アップロード用
MEDIA_ROOT = '/var/www/{}/media'.format(PROJECT_NAME)    
# 240414追加  本人確認や請求書の画像アップロード用、241124パス変更（現場で使えるDjangoの教科書p148に従う）
# staticファイルはデフォルトでは、アプリ下のstaticフォルダからしか読み取れない
# ここで個別に指定することで読み込めるようにする


# 開発環境では「http」しか対応していない
PROTOCOL = os.environ.get('SITE_PROTOCOL', 'http')
DOMAIN = os.environ.get('SITE_DOMAIN', 'localhost:8000')
SITE_URL = f"{PROTOCOL}://{DOMAIN}"

LOGGING = {

  # スキームバージョンは「1」固定
  'version': 1,
  # 既存のロガーを無効化するかどうか
  'disable_existing_loggers': False,


  # ログのフォーマットを定義するフォーマッタ
  # 出力例 [2026-09-09 07:44:02] INFO [app.main:25] サーバーを起動しました。
  'formatters': {
    # 開発環境用のフォーマッタ
    'developement': {
      'format': '[%(asctime)s] %(levelname)s [%(name)s:%(lineno)s] %(message)s',
      'datefmt': '%Y-%m-%d %H:%M:%S',
    },
  },

  # ログの出力先やフォーマットを定義するハンドラ
  'handlers': {

    # 標準出力をするために定義（各ログ設定内のhandlersで'console'と指定）
    'console': {
      'class': 'logging.StreamHandler', # StreamHandler(標準出力機能)を使用
      'formatter': 'developement', # 下記で定義したformatterを使用する
    },
  },


  # ログの出力レベルを定義するロガー
  'loggers': {

    # Djangoのロガー
    # データベースクエリやリクエスト処理等、Djangoのフレームワークのログ)
    'django': {
      'handlers': ['console'],
      'level': 'INFO',
      # DEBUG以上の重要度（DEBUG, INFO, WARNING, ERROR, CRITICAL）の情報を出力
      'propagate': True,
    },

    # アプリケーションのロガー
    # 自分でprint関数などで出力した内容
    'qneeproject': {
      'handlers': ['console'],
      'level': 'DEBUG',
      'propagate': True,
    },
    # その他のロガー
    '': {
      'handlers': ['console'],
      'level': 'DEBUG',
      'propagate': True,
    },
  },
}

# DATABASESはbase.py

# Database
# https://docs.djangoproject.com/en/4.2/ref/settings/#databases

#DATABASES = {
#  'default': {
#    'ENGINE': 'django.db.backends.sqlite3',
#    'NAME': BASE_DIR / 'db.sqlite3',
#  }
#}
