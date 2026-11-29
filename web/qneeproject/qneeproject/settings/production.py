from .base import *

# .envファイルから読み取るための対応。.envファイルは.gitignoreに加える 24/11/23
# なお、environ.Env()は環境変数からも、バージョン管理外のファイルからも読み取り可能
import os
import environ

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False

env = environ.Env()
envpath = '/var/www/app1/web/qneeproject/.env'
env.read_env(envpath)

# .env ファイルが存在する場合のみ読み込む
if Path(envpath).exists(): env.read_env(str(envpath))
print(f'Loaded environment variables from: {envpath}')


# 1. 【超重要】django-environ を完全にバイパスして値を確定させる
# OSの環境変数、または .env から直接 Python で値を引き抜きます
SECRET_KEY = os.environ.get('SECRET_KEY')
# 2. それでも見つからない（.envが読めていない）場合の最終防衛策
if not SECRET_KEY: SECRET_KEY = 'django-insecure-fallback-dev-key'

ALLOWED_HOSTS =env.list('ALLOWED_HOSTS')
print(f'ALLOWED_HOSTS={ALLOWED_HOSTS}')
#ALLOWED_HOSTS = ['*']

# 本番環境のみAWSのS3を使うためのインストール 20261126
# ベースの INSTALLED_APPS に追加する（上書きではない）
INSTALLED_APPS += [
    "storages",
]

STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": "my-app-private-media",  # 作成したS3バケット名
            "region_name": "ap-northeast-1",        # リージョン
            "location": "media",                    # バケット内の保存先プレフィックス（任意）
            "default_acl": None,                    # パブリック公開しない（非公開）
            "querystring_auth": True,               # 署名付きURLを発行してアクセスを許可
            "querystring_expire": 3600,             # 署名付きURLの有効期限（秒。例: 1時間）
            "file_overwrite": False,                # 同名ファイルの意図しない上書きを防止
        },
    },
    "staticfiles": {
        # 静的ファイル(CSS/JS)をEC2のNginx等から配信する場合はそのまま維持
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

LOGGING = {

  # スキームバージョンは「1」固定
  'version': 1,
  # 既存のロガーを無効化するかどうか
  'disable_existing_loggers': False,

  # ログのフォーマットを定義するフォーマッタ
  # 出力例 [2026-09-09 07:44:02] INFO [app.main:25] サーバーを起動しました。
  'formatters': {   
    # 本番環境用のフォーマッタ
    'production': {
      'format': '[%(asctime)s] %(levelname)s [%(name)s:%(lineno)s] %(message)s',
      'datefmt': '%Y-%m-%d %H:%M:%S',
    },
  },

  # ログの出力先やフォーマットを定義するハンドラ
  'handlers': {

    # 標準出力をするために定義（各ログ設定内のhandlersで'console'と指定）
    'file': {
      'level': 'DEBUG',
      'class': 'logging.FileHandler',
      'filename': '/var/log/{}/app.log'.format(PROJECT_NAME),
      'formatter': 'production', # 下記で定義したformatterを使用する
    },
  },

  # ログの出力レベルを定義するロガー
  'loggers': {

    # Djangoのロガー
    # データベースクエリやリクエスト処理等、Djangoのフレームワークのログ)
    'django': {
      'handlers': ['file'],
      'level': 'DEBUG',
      # DEBUG以上の重要度（DEBUG, INFO, WARNING, ERROR, CRITICAL）の情報を出力
      'propagate': True,
    },

    # アプリケーションのロガー
    # 自分でprint関数などで出力した内容
    'qneeproject': {
      'handlers': ['file'],
      'level': 'DEBUG',
      'propagate': True,
    },
    # その他のロガー
    '': {
      'handlers': ['file'],
      'level': 'DEBUG',
      'propagate': True,
    },
  },
}

# Database
# https://docs.djangoproject.com/en/4.2/ref/settings/#databases

#DATABASES = {
#  'default': {
#    'ENGINE': 'django.db.backends.sqlite3',
#    'NAME': BASE_DIR / 'db.sqlite3',
#  }
#}

# 本番環境でのPROTOCOL, DOMAIN, SITE_URLを設定
PROTOCOL = os.environ.get('SITE_PROTOCOL', 'https')
DOMAIN = os.environ.get('SITE_DOMAIN', 'localhost:8000')
SITE_URL = f"{PROTOCOL}://{DOMAIN}"

#DATABASES = {
#  'default': {
#    'ENGINE': 'django.db.backends.mysql',
#    'NAME': 'qnee_db',
#    'USER': 'shuichiro',
#    'PASSWORD': '921Story552@',
#    'HOST': 'localhost',
#    'PORT': '3306',
#    'ATOMIC_REQUESTS': True, # 最後まで問題なければcommit、例外あればトランザクションはロールバック
#  }
#eixt}