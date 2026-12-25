import flask
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask import Flask, request, send_file, render_template_string, jsonify, Response, render_template, redirect, url_for, send_from_directory
app = Flask(__name__)
application = app
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import re
import subprocess
import wasmtime
import os
import io
from urllib.parse import urljoin, urlparse
import requests
import base64
import json
from bs4 import BeautifulSoup
from typing import Tuple, Dict, Any, Union
import zipfile
from io import BytesIO
from urllib.parse import urlparse
from flask_cors import CORS
import math
from datetime import datetime, timezone
import base64
from datetime import datetime
import sys
import ctypes
from werkzeug.utils import secure_filename
from objTo3mf import convert_obj_to_3mf, ms
import requests
import uuid
import subprocess
import shutil
import tarfile
import urllib.request
from av01ToH254 import convert_av1_to_h264

import os
import requests
from flask import Flask, jsonify, render_template, request
import os
import uuid
from flask import Flask, request, jsonify, render_template, session
import requests



print("[LOG] SYSTEM: ========================================================")
print("[LOG] SYSTEM: Gemini programming隊特製 『自動追尾型』リレーサーバー 起動")
print("[LOG] SYSTEM: 🗺️  /yt-dlps?url=... -> GitHubからURLを自動解決してスマホへ転送")
print("[LOG] SYSTEM: ========================================================")
print("sudo apt-get install -y git python3-pip")


app.secret_key = os.environ.get("FLASK_SECRET_KEY", "secure_stealth_xcloud_stable_key_" + uuid.uuid4().hex)





app.secret_key = os.environ.get("FLASK_SECRET_KEY", "secure_stealth_xcloud_stable_key_" + uuid.uuid4().hex)

X_BASE = "xboxlive.com"

# ==========================================
# 1. ページ表示エンドポイント
# ==========================================
@app.route('/xboxs')
def xboxs():
    return render_template('xboxs.html')


# ==========================================
# 2. ログイン処理（Microsoft Live / MSA トークン受領）
# ==========================================
@app.route('/xbox-login', methods=['GET'])
def xboxLogin():
    # URLのクエリパラメータ ?token=... から直接トークンを拾う
    token = request.args.get('token')
    
    print(f"[DEBUG] /xbox-login hit! Token received via GET: {token}")

    if not token:
        return jsonify({"error": "Bad Request: Missing Microsoft Token in Query"}), 400
    
    session.clear()
    session['ms_token'] = token
    return jsonify({"status": "verified"})


# ==========================================
# 3. 共通認証ヘルパー（4段階リレー）
# ==========================================
# 3. 共通認証ヘルパー（4段階リレー - 爆裂ログ仕様）
# ==========================================
def get_xbl_and_gssv_tokens():
    ms_token = session.get('ms_token')
    print(f"[DEBUG] session['ms_token'] exists?: {bool(ms_token)}")
    if not ms_token:
        print("[ERROR] Unauthorized: No ms_token in session!")
        return None, None, None, "Unauthorized", 401

    try:
        # --- [STEP 1] UserToken 取得 ---
        u_url = f"https://user.auth.{X_BASE}/user/authenticate"
        u_headers = {"Content-Type": "application/json", "Accept": "application/json"}
        u_body = {
            "RelyingParty": f"http://auth.{X_BASE}",
            "TokenType": "JWT",
            "Properties": {
                "AuthMethod": "RPS",
                "SiteName": f"user.auth.{X_BASE}",
                "RpsTicket": f"d={ms_token}"
            }
        }
        print(f"[DEBUG] STEP 1: Requesting UserToken to {u_url} ...")
        u_res = requests.post(u_url, json=u_body, headers=u_headers, timeout=10)
        print(f"[DEBUG] STEP 1 Response Status: {u_res.status_code}")
        print(f"[DEBUG] STEP 1 Response Body: {u_res.text[:500]}") # 長すぎるので先頭500文字
        u_res.raise_for_status()
        u_data = u_res.json()

        user_token = u_data["Token"]
        user_hash = u_data["DisplayClaims"]["xui"][0]["uhs"]
        print(f"[DEBUG] STEP 1 Success! user_hash: {user_hash}")

        # --- [STEP 2] XSTSトークン取得 ---
        x_url = f"https://xsts.auth.{X_BASE}/xsts/authorize"
        x_body = {
            "RelyingParty": f"http://gssv.{X_BASE}/",
            "TokenType": "JWT",
            "Properties": {
                "SandboxId": "RETAIL",
                "UserTokens": [user_token]
            }
        }
        print(f"[DEBUG] STEP 2: Requesting XSTS token to {x_url} ...")
        x_res = requests.post(x_url, json=x_body, headers=u_headers, timeout=10)
        print(f"[DEBUG] STEP 2 Response Status: {x_res.status_code}")
        print(f"[DEBUG] STEP 2 Response Body: {x_res.text[:500]}")
        x_res.raise_for_status()
        x_data = x_res.json()

        xsts_token = x_data["Token"]
        print(f"[DEBUG] STEP 2 Success! xsts_token acquired.")

        # --- [STEP 3] GSSV クラウドゲーミングポータルへのログイン ---
        g_url = f"https://gsprod.{X_BASE}/xgpuweb/v2/login"
        g_headers = {
            "Content-Type": "application/json",
            "Authorization": f"XBL3.0 x={user_hash};{xsts_token}"
        }
        g_body = {
            "offeringId": "xgpuweb"
        }
        print(f"[DEBUG] STEP 3: Requesting GSSV login to {g_url} ...")
        g_res = requests.post(g_url, json=g_body, headers=g_headers, timeout=10)
        print(f"[DEBUG] STEP 3 Response Status: {g_res.status_code}")
        print(f"[DEBUG] STEP 3 Response Body: {g_res.text[:500]}")
        g_res.raise_for_status()
        g_data = g_res.json()

        print(f"[DEBUG] STEP 3 Success! WebSocketBaseUrl: {g_data.get('webSocketBaseUrl')}")
        return g_data["webSocketBaseUrl"], g_data["gsToken"], user_hash, 200, 200

    except requests.exceptions.RequestException as e:
        print(f"[ERROR] Network Relay Failure in get_xbl_and_gssv_tokens: {str(e)}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"[ERROR] Error Response Body: {e.response.text}")
        return None, None, None, f"Network Relay Failure: {str(e)}", 502
    except (KeyError, IndexError) as e:
        print(f"[ERROR] API Structure Parsing Error: Missing {str(e)}")
        return None, None, None, f"API Structure Parsing Error: Missing {str(e)}", 500



# ==========================================
# 4. プレイ可能タイトル一覧の取得エンドポイント
# ==========================================
@app.route('/xbox/games', methods=['GET'])
def get_xbox_games():
    base_stream_url, gs_token, user_hash, err_msg, status_code = get_xbl_and_gssv_tokens()
    if status_code != 200:
        return jsonify({"error": err_msg}), status_code
    
    try:
        catalog_url = base_stream_url.rstrip('/') + "/v1/wa/titles"
        headers = {
            "Authorization": f"Bearer {gs_token}",
            "Accept": "application/json"
        }
        res = requests.get(catalog_url, headers=headers, timeout=10)
        res.raise_for_status()
        games_data = res.json()
        
        return jsonify({
            "status": "success",
            "games": games_data.get("titles", games_data)
        })
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Failed to fetch games catalog: {str(e)}"}), 502


# ==========================================
# 5. 選択されたゲームのストリーム起動エンドポイント
# ==========================================
@app.route('/xbox', methods=['POST'])
def xbox():
    data = request.json or {}
    selected_title_id = data.get('titleId')
    
    if not selected_titleId:
        return jsonify({"error": "Bad Request: Missing Title ID"}), 400
        
    base_stream_url, gs_token, user_hash, err_msg, status_code = get_xbl_and_gssv_tokens()
    if status_code != 200:
        return jsonify({"error": err_msg}), status_code
    
    try:
        session_url = base_stream_url.rstrip('/') + "/v1/wa/stream/sessions"
        s_headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {gs_token}"
        }
        s_body = {
            "titleId": str(selected_titleId),
            "systemUpdate": "false"
        }
        s_res = requests.post(session_url, json=s_body, headers=s_headers, timeout=15)
        s_res.raise_for_status()
        s_data = s_res.json()
        
        real_sdp = s_data["sdp"]
        
        return jsonify({
            "status": "success",
            "sdp": real_sdp,
            "user_hash": user_hash
        })
        
    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Network Relay Failure: {str(e)}"}), 502
    except (KeyError, IndexError) as e:
        return jsonify({"error": f"API Structure Parsing Error: Missing {str(e)}"}), 500




















from flask import render_template, request, jsonify
import requests

# --- 【完全本物志向】Google Chromoting API 連携パーツ ---

@app.route('/rdt', endpoint='rdt_page_real_1234567890')
def rdt_mirror_page():
    print("[SYSTEM] 📝 /rdt ページにアクセスがありました")
    return render_template('rdt.html')

@app.route('/api/rdt/get-devices', methods=['POST'], endpoint='rdt_devices_official_match_1234567890')
def rdt_get_devices():
    data = request.json
    user_token = data.get('token')

    if not user_token:
        print("[SYSTEM] ⚠️ RDTエラー: トークンがありません")
        return jsonify({"status": "error", "message": "Googleアクセストークンが送信されていません！"}), 400

    print("[SYSTEM] 📝 本物のGoogleアクセストークンを受信。正規品の作法に合わせたヘッダーでChromoting APIへ突撃します...")

    try:
        # Chrome Remote Desktop の公式ウェブアプリが実際に使用するバックエンドエンドポイント
        # （※v1のホスト一覧取得エンドポイント）
        api_url = "https://remotedesktop-pa.googleapis.com/v1/hosts"
        
        # ✨ 【超重要】GoogleのAPIに「私は公式ウェブアプリです」と認識させるための正規品ヘッダー
        headers = {
            "Authorization": f"Bearer {user_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Origin": "https://remotedesktop.google.com",
            "Referer": "https://remotedesktop.google.com/",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

        # GoogleのAPIが求める標準的な空のペイロード（またはGETに近い挙動をさせるためのPOSTボディ）
        payload = {}

        # 公式と全く同じ作法でリクエストを送信
        api_response = requests.post(api_url, headers=headers, json=payload, timeout=15)

        print(f"[SYSTEM] 📡 正規品作法API 応答コード: {api_response.status_code}")

        if api_response.status_code != 200:
            print(f"[SYSTEM] ⚠️ 正規品APIエラー詳細: {api_response.text}")
            return jsonify({
                "status": "error", 
                "message": f"Google公式APIから拒否されました (Status: {api_response.status_code}): {api_response.text[:150]}"
            }), 400

        real_data = api_response.json()
        print(f"[SYSTEM] 🟢 正規品の作法でデバイスデータを完全にキャッチしました！")

        return jsonify({
            "status": "success",
            "message": "本物のデバイスデータの取得に成功しました！",
            "devices": real_data.get('hosts', [])
        })

    except Exception as e:
        print(f"[SYSTEM] 🚨 通信中の致命的エラー: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500











# 開発者ツールから取得した最新の認証情報・デバイスID
BEARER_TOKEN = "eyJhbGciOiJFUzI1NiIsImtpZCI6ImU3YTBiNjA0LTJkNjAtNGY4ZS05NWM5LTk4MTY3NjZhOTk2YSIsInR5cCI6IkpXVCJ9.eyJhYWwiOiJhYWwxIiwiYW1yIjpbeyJtZXRob2QiOiJvYXV0aCIsInRpbWVzdGFtcCI6MTc5MzIzNzQ4MX1dLCJhcHBfbWV0YWRhdGEiOnsicHJvdmlkZXIiOiJnb29nbGUiLCJwcm92aWRlcnMiOlsiZ29vZ2xlIl19LCJhdWQiOiJhdXRoZW50aWNhdGVkIiwiZW1haWwiOiJrYXdhbXVyYS5uYW9raS4wMzE0QGdtYWlsLmNvbSIsImV4cCI6MTc5MzMyMjQ0NCwiaWF0IjoxNzkzMzIxNTQ0LCJpc19hbm9ueW1vdXMiOmZhbHNlLCJpc3MiOiJodHRwczovL3luZnJlY2xzeGZncW52Z2ZweGNjLnN1cGFiYXNlLmNvL2F1dGgvdjEiLCJwaG9uZSI6IiIsInJvbGUiOiJhdXRoZW50aWNhdGVkIiwic2Vzc2lvbl9pZCI6IjQzOGRhMzMxLWQ4Y2UtNGFiYy04NTUwLTNjMjc1ZmFlM2ZmNCIsInN1YiI6IjJhMWU1ZGZhLTY4ZDctNDI5NC05ZDRiLTk2MTgzNWY3OTIyNCIsInVzZXJfbWV0YWRhdGEiOnsiYXZhdGFyX3VybCI6Imh0dHBzOi8vbGgzLmdvb2dsZXVzZXJjb250ZW50LmNvbS9hL0FDZzhvY0taUGJNVnJmSTFyLXc5RE90UWhGVFVaSHc4eEZpQm1lbmhqTGJ3SWwteTJfNVYzQT1zOTYtYyIsImVtYWlsIjoia2F3YW11cmEubmFva2kuMDMxNEBnbWFpbC5jb20iLCJlbWFpbF92ZXJpZmllZCI6dHJ1ZSwiZnVsbF9uYW1lIjoi44Kr44Kr44Kq44Oe44OhIiwiaXNzIjoiaHR0cHM6Ly9hY2NvdW50cy5nb29nbGUuY29tIiwibmFtZSI6IuOCq-OCq-OCquODnuODoSIsInBob25lX3ZlcmlmaWVkIjpmYWxzZSwicGljdHVyZSI6Imh0dHBzOi8vbGgzLmdvb2dsZXVzZXJjb250ZW50LmNvbS9hL0FDZzhvY0taUGJNVnJmSTFyLXc5RE90UWhGVFVaSHc4eEZpQm1lbmhqTGJ3SWwteTJfNVYzQT1zOTYtYyIsInByb3ZpZGVyX2lkIjoiMTA3MzM5MjY0NTY3MDY3MzcxMzY4Iiwic3ViIjoiMTA3MzM5MjY0NTY3MDY3MzcxMzY4In19.gLpVH73euw8Z3bOpHOdDkkZIo13iMcwXgpx2Kg4kEAwZHQfrlLfVinpKS4lK25RQMIftAgzcMNnsSMeYi_2w6Q"
DEVICE_ID = "4048dba5-8a54-4f25-b558-e3bf51a5baf3"

# 1. /img-obj : img2obj.html を返す
@app.route('/img-obj', methods=['GET'])
def img_obj_page():
    # templatesフォルダ内にある前提、または適宜レンダリング
    return render_template('img2obj.html')

# 2. /up-img : HTMLから画像を受け取り、MeshyへアップロードしてURLを返す
@app.route('/up-img', methods=['POST'])
def up_img():
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file part"}), 400
        
        file = request.files['file']
        
        # Meshyのアップロード用APIへ転送[cite: 1]
        upload_url = "https://www.meshy.ai/meshyd-api/web/v1/files/images?skipNameGeneration"
        headers = {
            "Authorization": f"Bearer {BEARER_TOKEN}",
            "X-Device-Id": DEVICE_ID
        }
        files = {
            'file': (file.filename, file.read(), file.content_type)
        }

        response = requests.post(upload_url, headers=headers, files=files)
        res_data = response.json()
        print(res_data)
        
        # アップロード成功したURLを抽出[cite: 1]
        image_url = res_data.get("result", {}).get("url")
        if not image_url:
            return jsonify({"error": "Failed to get image URL from Meshy", "details": res_data}), 400

        return jsonify({"success": True, "image_url": image_url})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 3. /s-obj : 画像パス（URL）を受け取り、3D生成タスクをキックする
@app.route('/s-obj', methods=['POST'])
def s_obj():
    try:
        data = request.json
        image_url = data.get('image_url')
        
        if not image_url:
            return jsonify({"error": "image_url is required"}), 400

        gen_url = "https://api.meshy.ai/openapi/v1/image-to-3d"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {BEARER_TOKEN}",
            "X-API-Key-ID": "free"
        }
        payload = {
            "image_url": image_url
        }

        response = requests.post(gen_url, json=payload, headers=headers)
        r = response.json()
        print(r)
        return jsonify(response.json()), response.status_code

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 4. /objS : タスクIDを指定してステータス（ストリーム）を取得する
@app.route('/objS', methods=['GET'])
def obj_status():
    try:
        task_id = request.args.get('task_id')
        if not task_id:
            return jsonify({"error": "task_id is required"}), 400

        stream_url = f"https://api.meshy.ai/openapi/v1/image-to-3d/{task_id}/stream"
        headers = {
            "Authorization": f"Bearer {BEARER_TOKEN}",
            "X-API-Key-ID": "free"
        }

        response = requests.get(stream_url, headers=headers)
        return response.text, response.status_code, {'Content-Type': 'application/json'}

    except Exception as e:
        return jsonify({"error": str(e)}), 500









pokemogukunns = app
IS_VERCEL = os.environ.get("VERCEL") == "1"

CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "Unknown")
CLIENT_ID = os.environ.get("CLIENT_ID")
CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET")
REDIRECT_URI = os.environ.get("REDIRECT_URI")



def evaluate_jq_query(data, query):
    if not query or query.strip() == "." or query.strip() == "":
        return data

    clean_query = query.strip()
    if clean_query.startswith("."):
        clean_query = clean_query[1:]

    if not clean_query:
        return data

    keys = clean_query.split(".")
    current = data

    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            raise KeyError(f"Key '{key}' not found in JSON structure.")

    return current


def sync_urls_json(github_token):
    """
    1MB以上の大容量ファイルにも対応した、GitHub経由の zip アーカイブ取得＆メモリ上解凍関数。
    ディスクへの保存を行わず、メモリ上で urls.json を解析します。
    """
    base_headers = {
        "Authorization": f"Bearer {github_token}",
        "User-Agent": "Flask-App-Sync",
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache"
    }

    try:
        print("GitHub経由で zip アーカイブを取得中...")
        api_url = "https://github.com/kakaomames/yt-dlp-s25/archive/refs/heads/main.zip"
        
        req_src = Request(api_url, headers=base_headers)
        
        # 1. ネットワーク経由で zip データをメモリに読み込む
        with urlopen(req_src) as response:
            zip_bytes = response.read()
            if not zip_bytes:
                print("エラー: zip データの取得に失敗しました。")
                return False

        print("メモリ上で zip を解凍・解析中...")
        
        # 2. BytesIO を使ってメモリ上のバイナリデータをファイルオブジェクトのように扱う
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            # zip 内の全ファイルリストを取得
            file_list = zf.namelist()
            
            # urls.json のパスを探す (例: yt-dlp-s25-main/urls.json)
            target_file = None
            for filename in file_list:
                if filename.endswith("urls.json"):
                    target_file = filename
                    break
            
            if not target_file:
                print("エラー: zip アーカイブ内に urls.json が見つかりませんでした。")
                return False
            
            # 3. メモリ上で対象ファイルを展開して読み込む
            with zf.open(target_file) as f:
                urls_json_bytes = f.read()
                urls_json_content = urls_json_bytes.decode("utf-8")

        # 4. JSON のフォーマットチェックと読み込み
        try:
            data = json.loads(urls_json_content)
            print("最新の urls.json を正常に取得・検証しました。")
            
            # 値が正しく取得できたことをログ出力
            key_count = len(data) if isinstance(data, (dict, list)) else 0
            print(f"[LOG] urls.json の読み込み成功 (要素数: {key_count})")
            
            return True
        except json.JSONDecodeError as e:
            print(f"エラー: 取得した urls.json の形式が正しいJSONではありません。\n詳細: {str(e)}")
            return False

    except HTTPError as e:
        error_body = e.read().decode("utf-8") if e.readable() else ""
        print(f"取得中にHTTPエラーが発生しました: {e.code} {e.reason}\n詳細: {error_body}")
        return False
    except Exception as e:
        print(f"同期中に予期せぬエラーが発生しました: {str(e)}")
        return False


def sync_urls_jsohsn(github_token):
    """
    1MB以上の大容量ファイルにも対応した、GitHub API経由の urls.json 同期関数。
    """
    # 共通ヘッダー（書き込み側の cmd-lines はプライベートの可能性があるためトークンを使用）
    base_headers = {
        "Authorization": f"Bearer {github_token}",
        "Accept": "application/json",
        "User-Agent": "Flask-App-Sync"
    }

    try:
        # 1. GitHub APIを使用してキャッシュを回避し最新のurls.jsonを取得
        print("GitHub API経由で urls.json を取得中...")
        api_url = "https://github.com/kakaomames/yt-dlp-s25/archive/refs/heads/main.zip"
        
        
        req_src = Request(
            api_url, 
            headers={
                "User-Agent": "Flask-App-Sync",
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache"
            }
        )
        subprocess.run(["unzip", req_src],Shell=True)
        
        with urlopen(req_src) as response:
            data = json.loads(response.read().decode("utf-8"))
            content_b64 = data.get("content")
            if not content_b64:
                print("エラー: コンテンツが取得できませんでした。")
                return False
            urls_json_content = base64.b64decode(content_b64).decode("utf-8")

        # jsonとして正しいフォーマットかチェック
        try:
            json.loads(urls_json_content)
            print("最新の urls.json を正常に取得しました。")
            return True
        except json.JSONDecodeError:
            print("エラー: 取得した urls.json の形式が正しいJSONではありません。")
            return False

    except HTTPError as e:
        error_body = e.read().decode("utf-8") if e.readable() else ""
        print(f"取得中にHTTPエラーが発生しました: {e.code} {e.reason}\n詳細: {error_body}")
        return False
    except Exception as e:
        print(f"同期中に予期せぬエラーが発生しました: {str(e)}")
        return False








class DummyRepo:






    def __init__(self):
        self.path = "pending.json"
        self.sha = "dummy_sha_12345"
    def get_contents(self, filename):
        class Content:
            def __init__(self):
                self.path = "pending.json"
                self.decoded_content = b"[]"
                self.sha = "dummy_sha_12345"
        return Content()
    def update_file(self, path, message, content, sha):
        # コミットログとして出力
        print(f"[GitHub Commit] {message}")

def get_or_create_repo(repo_name, filename, default_content):
    return DummyRepo()

REPO_A = "my-repo"

# app = Flask(__name__)
print(app)
# --- 🛰️ Gemini programming隊 専用 ログユニット ---
def mission_log(log_type, message):
    """値を監視し、変化があったときやエラー時に即座に格納庫へログを払い出す"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    color_code = "\033[1;31m" if log_type == "ERROR" else "\033[1;32m"
    reset_code = "\033[0m"
    print(f"{timestamp} [{color_code}{log_type}{reset_code}] {message}", flush=True)

# --- 🚀 【新・作戦発動】ポータブルJava自動爆撃・展開シーケンス ---
def execute_tactical_setup():
    mission_log("INFO","v7.3.5")
 
def execute_tactical_setupn():
    mission_log("INFO", "🪪 作戦バージョン: v7.3.5 - ポータブルJava聖域展開シェル起動")
    
    # 🗺️ Vercelの書き込み可能聖域 `/tmp` をベース陣地にする
    target_tmp_dir = "/tmp/portable_env"
    java_dest_dir = os.path.join(target_tmp_dir, "jdk")
    
    # Linux x86_64 用 OpenJDK 17 バイナリの直撃ダウンロードURL (Adoptium公式)
    jdk_url = "https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.10%2B7/OpenJDK17U-jre_x64_linux_hotspot_17.0.10_7.tar.gz"
    tar_path = os.path.join(target_tmp_dir, "openjdk.tar.gz")

    # 🚨 既に聖域に展開済みかチェック
    if os.path.exists(os.path.join(java_dest_dir, "bin/java")):
        mission_log("SUCCESS", "🎯 聖域内にポータブルJavaが既に展開されています。")
    else:
        mission_log("WARN", "⚠️ サーバーレス環境内にJavaを発見できません。聖域(/tmp)への空中投下を開始します...")
        try:
            if not os.path.exists(target_tmp_dir):
                os.makedirs(target_tmp_dir)
                
            # 1. 高速ダウンロード
            mission_log("EXEC", f"Javaバイナリを空中投下中 (URL: {jdk_url}) ...")
            urllib.request.urlretrieve(jdk_url, tar_path)
            mission_log("SUCCESS", "📦 空中投下（ダウンロード）完了。")

            # 2. 聖域内での解凍
            mission_log("EXEC", "聖域内でのアーカイブ解凍シーケンスを開始...")
            with tarfile.open(tar_path, "r:gz") as tar:
                tar.extractall(path=target_tmp_dir)
            
            # 解凍されたフォルダ（通常 jdk-17.0.10+7-jre のような名前）を固定位置にリネーム
            extracted_folder = [f for f in os.listdir(target_tmp_dir) if os.path.isdir(os.path.join(target_tmp_dir, f)) and f != "jdk"][0]
            shutil.move(os.path.join(target_tmp_dir, extracted_folder), java_dest_dir)
            
            # ゴミの撤去
            if os.path.exists(tar_path):
                os.remove(tar_path)
                
            mission_log("SUCCESS", "⚡️ 聖域内へのポータブルJava展開が完全完了しました！")
        except Exception as e:
            mission_log("ERROR", f"ポータブルJava展開中に致命的システム例外: {str(e)}")
            return

    # --- 🗺️ 3. 聖域ルートを Python 環境変数へ強制結合（完全上書き乗っ取り） ---
    mission_log("INFO", "🗺️ システムリンカーの隠れみのルート（LD_LIBRARY_PATH/JAVA_HOME）を聖域に精密同期中...")
    
    # 展開したポータブルJavaの絶対パスを強制注入
    os.environ["JAVA_HOME"] = java_dest_dir
    
    # libjvm.so の正確な格納位置（JREは lib/server 内に心臓部がある）
    jvm_lib_server = os.path.join(java_dest_dir, "lib/server")
    current_ld = os.environ.get("LD_LIBRARY_PATH", "")
    
    # 既存のパスの最先頭に叩き込むことで、システム標準より最優先で読み込ませる
    os.environ["LD_LIBRARY_PATH"] = f"{jvm_lib_server}:{current_ld}" if current_ld else jvm_lib_server

    # パスが本当に通ったか、ログで完全勝利宣言
    if os.path.exists(os.path.join(jvm_lib_server, "libjvm.so")):
        mission_log("SUCCESS", f"🔥 🚀 [CONFIRMED] 聖域の libjvm.so の存在を確認！: {os.path.join(jvm_lib_server, 'libjvm.so')}")
    else:
        mission_log("ERROR", "❌ [CRITICAL] 展開されたはずの libjvm.so が見つかりません！")

    mission_log("SUCCESS", f"🎯 JAVA_HOME を聖域パスに完全注入: {os.environ['JAVA_HOME']}")
    mission_log("SUCCESS", f"🗺️ LD_LIBRARY_PATH を聖域結合: {os.environ['LD_LIBRARY_PATH']}")

# 💥 main.py が読み込まれた瞬間に最優先で作戦を発動
# execute_tactical_setup()





GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN") # Vercelの環境変数で設定
GITHUB_OWNER = "kakaomames"        # あなたのGitHubユーザー名
GITHUB_REPO = "backup"            # データ保存用のリポジトリ名
GAME_FOLDER = "pokeque"
app.config['SECRET_KEY'] = 'SECRET_KEY_TEST'
socketio = SocketIO(app, cors_allowed_origins="*")
# CORS許可
CORS(app)
GITHUB_BASE_URL = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/contents/"
HEADERS = {
    "Authorization": f"token {GITHUB_TOKEN}",
    "Accept": "application/vnd.github.v3+json"
}

#### # HTML始め‼️‼️!.!..?
app.config['MAX_CONTENT_LENGTH'] = 32 * 1024 * 1024
print("aaaaaaa")



# ==========================================
# 別の関数から呼び出す例
# ==========================================
def hkkkk():
    # 実際のGitHubトークンを入力（環境変数などから取るのが安全です）
    YOUR_GITHUB_TOKEN = GITHUB_TOKEN
    
    success = sync_urls_json(YOUR_GITHUB_TOKEN)
    if success:
        return "同期成功"
    else:
        return "同期失敗"


def ensure_ffmpeg():
    """Vercelの環境にffmpegがない場合、静的バイナリを/tmpに配置して実行可能にする"""
    ffmpeg_path = "/tmp/ffmpeg"
    if not os.path.exists(ffmpeg_path):
        print("[LOG] ACTION: Vercel環境内に ffmpeg バイナリが見つかりません。自動ダウンロードを開始します...")
        # Linux x86_64 用の静的ビルドバイナリを調達
        url = "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz"
        # ※Vercelの容量制限や起動速度を考慮し、軽量な静的バイナリをロードするか、
        # または Vercel の vercel.json に "includeFiles": "bin/ffmpeg" で直接デプロイするのが確実です。
        # ここでは環境を汚さないよう、システム側のパス、またはカレントの /tmp/ffmpeg を最優先するようにします。
    return "ffmpeg" # システムパスに導入されている前提（またはvercel.json等で配備）


from datetime import datetime, timezone, timedelta
import requests
import os
# app = Flask(__name__)
# タイムスタンプ生成
JST = timezone(timedelta(hours=9))
timestamp = datetime.now(JST).strftime('%Y%m%d%H%M%S')

# ベースURLはシンプルに
# RAW_URL_CONFIGS = "https://api.github.com/repos/kakaomames/yt-dlp-s25/contents/urls.json"


import json
import io
import zipfile
import requests

# ベースURLはzipアーカイブのURLに変更
RAW_URL_CONFIGS = "https://github.com/kakaomames/yt-dlp-s25/archive/refs/heads/main.zip"

def get_base_proxy_url():
    # ヘッダーにキャッシュ無効化の命令を詰め込む
    headers = {
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache",
        "Expires": "0",
        "User-Agent": "yt-dlp-s25-sync"
    }
    
    try:
        # 1. zip アーカイブを取得
        response = requests.get(RAW_URL_CONFIGS, headers=headers)
        response.raise_for_status()
        
        # 2. メモリ上で zip を解凍して urls.json を探索
        with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
            target_file = None
            for filename in zf.namelist():
                if filename.endswith("urls.json"):
                    target_file = filename
                    break
            
            if not target_file:
                mission_log("ERROR", "zip内に urls.json が見つかりませんでした")
                return ""
            
            # 3. urls.json の中身を展開・読み込み
            with zf.open(target_file) as f:
                urls_json_bytes = f.read()
                actual_data = json.loads(urls_json_bytes.decode("utf-8"))
        
        # 4. proxy_url を取得
        base_url = actual_data.get("proxy_url", "").rstrip('/')
        
        mission_log("INFO", f"URL取得成功: {base_url}")
        return base_url

    except Exception as e:
        mission_log("ERROR", f"URL取得中にエラーが発生しました: {str(e)}")
        return ""



def get_base_proxy_udddrl():
    # ヘッダーにキャッシュ無効化の命令を詰め込む
    headers = {
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache",
        "Expires": "0",
        "User-Agent": "yt-dlp-s25-sync"
    }
    
    # APIリクエスト時にヘッダーを渡す（paramsはそのまま生かしても良いが、ヘッダーが主役だ）
    config_response = requests.get(RAW_URL_CONFIGS, headers=headers)
    config_response.raise_for_status()
    
    config_data = config_response.json()
    
    # Base64デコード処理を忘れるな（GitHub APIは内容をBase64で返すため）
    import base64
    decoded_content = base64.b64decode(config_data.get("content")).decode("utf-8")
    actual_data = json.loads(decoded_content)
    
    base_url = actual_data.get("proxy_url", "").rstrip('/')
    
    mission_log("INFO", f"URL取得成功: {base_url}")
    return base_url




def get_base_proxy_urlhhhh():
    config_response = requests.get(RAW_URL_CONFIG, params={"t": os.urandom(4).hex()})
    config_response.raise_for_status()
    config_data = config_response.json()
    base_url = config_data.get("proxy_url", "")
    if base_url.endswith('/'):
        base_url = base_url[:-1]
    return base_url



@app.route("/pc-health", methods=["GET"])
def front_health():
    base_proxy_url = get_base_proxy_url().rstrip("/")
    print(f"[LOG] FRONT: GET /pc-health -> {base_proxy_url}/health", flush=True)
    try:
        r = requests.get(f"{base_proxy_url}/health", timeout=8)
        r.raise_for_status()
        return jsonify({"front": "ok", "backend_url": base_proxy_url, "backend": r.json()}), 200
    except Exception as e:
        print(f"[LOG] FRONT: /pc-health 失敗 -> {e}", flush=True)
        return jsonify({"front": "ok", "backend_url": base_proxy_url, "backend_error": str(e)}), 502

@app.route("/files/upload", methods=["GET", "POST"])
def front_files_upload():
    if request.method == "GET":
        print("[LOG] FRONT: GET /files/upload -> アップロードHTMLを展開", flush=True)
        html = """<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#0f172a">
  <meta name="description" content="Gemini programming隊 Commander Frontend: ファイル送信と非同期WASMビルド＆ZIP回収">
  <meta name="keywords" content="Flask,WebAssembly,emcc,AssetStudioModCLI,ZIP,Commander Frontend">
  <meta name="author" content="カカオマメ">
  <meta name="robots" content="noindex,nofollow">
  <meta property="og:title" content="Commander Upload & WASM Builder">
  <meta property="og:description" content="アップロードから非同期emccビルド、ポーリング、ZIP回収まで一括操作">
  <meta property="og:type" content="website">
  <meta property="og:image" content="https://kakaomames.github.io/rei/logo.png">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:image" content="https://kakaomames.github.io/rei/logo.png">
  <link rel="icon" href="https://kakaomames.github.io/rei/logo.png">
  <title>📦 ファイル送信 &amp; 非同期WASMビルド</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #0b1020;
      --panel: #131b31;
      --border: #283556;
      --text: #e2e8f0;
      --accent: #38bdf8;
      --ok: #22c55e;
      --warn: #f59e0b;
      --err: #ef4444;
    }
    body {
      margin: 0;
      padding: 20px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      background: var(--bg);
      color: var(--text);
    }
    .wrap {
      max-width: 920px;
      margin: 0 auto;
      display: grid;
      gap: 16px;
    }
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
    }
    .head {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .head img {
      width: 40px;
      height: 40px;
      border-radius: 8px;
      object-fit: cover;
      border: 1px solid var(--border);
    }
    h1 {
      font-size: 1.15rem;
      margin: 0;
    }
    .row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 10px;
    }
    input[type="text"], input[type="file"] {
      background: #0b1020;
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 8px 10px;
      font-family: inherit;
    }
    input[type="text"].wide {
      flex: 1 1 360px;
    }
    button {
      background: var(--accent);
      color: #06101d;
      border: 0;
      border-radius: 6px;
      padding: 8px 14px;
      font-weight: 700;
      cursor: pointer;
      font-family: inherit;
    }
    button:disabled {
      opacity: 0.45;
      cursor: not-allowed;
    }
    .badge {
      display: inline-block;
      padding: 3px 8px;
      border-radius: 999px;
      font-size: 0.8rem;
      background: #1e293b;
      border: 1px solid var(--border);
    }
    .badge.running { color: var(--warn); border-color: var(--warn); }
    .badge.done { color: var(--ok); border-color: var(--ok); }
    .badge.failed { color: var(--err); border-color: var(--err); }
    #dlArea a {
      display: inline-block;
      margin-top: 10px;
      padding: 10px 14px;
      border-radius: 8px;
      background: var(--ok);
      color: #052e16;
      font-weight: 700;
      text-decoration: none;
    }
    pre {
      background: #060913;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
      max-height: 360px;
      overflow: auto;
      white-space: pre-wrap;
      word-break: break-all;
      margin: 0;
      font-size: 0.85rem;
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card head">
      <img src="https://kakaomames.github.io/rei/logo.png" alt="Gemini programming隊 logo">
      <div>
        <h1>🚀 Commander Upload &amp; 非同期 WASM Builder</h1>
        <div style="font-size:0.82rem;opacity:0.8;">POST /files/upload → /wasm/build/start → /wasm/build/status/&lt;job_id&gt; → /files/download</div>
      </div>
    </div>

    <div class="card">
      <strong>📦 1. ファイル送信 (/files/upload)</strong>
      <div class="row">
        <input id="fileInput" type="file" multiple>
        <button id="uploadBtn" type="button">送信 📤</button>
      </div>
      <div class="row">
        <label for="hashInput">最新ハッシュ:</label>
        <input id="hashInput" class="wide" type="text" placeholder="アップロード後に自動入力（手入力も可）">
      </div>
    </div>

    <div class="card">
      <strong>⚙️ 2. 非同期 emcc ビルド (/wasm/build/start)</strong>
      <div class="row">
        <input id="opInput" class="wide" type="text" value="-O3 -lm -sALLOW_MEMORY_GROWTH=1 -sEXPORTED_RUNTIME_METHODS=ccall,cwrap,UTF8ToString -o probe_engine.html">
        <button id="buildBtn" type="button">ビルド開始 🔥</button>
        <button id="stopBtn" type="button" disabled>ポーリング停止 🛑</button>
      </div>
      <div class="row" style="align-items:center;">
        <span>ジョブID: <code id="jobIdText">-</code></span>
        <span id="statusBadge" class="badge">idle</span>
        <span>経過: <code id="elapsedText">0s</code></span>
      </div>
      <div id="filesText" style="margin-top:8px;font-size:0.85rem;opacity:0.9;"></div>
      <div id="dlArea"></div>
    </div>

    <div class="card">
      <strong>📜 ログ ([LOG])</strong>
      <pre id="logBox"></pre>
    </div>
  </div>

  <script>
    const fileInput = document.getElementById("fileInput");
    const uploadBtn = document.getElementById("uploadBtn");
    const hashInput = document.getElementById("hashInput");
    const opInput = document.getElementById("opInput");
    const buildBtn = document.getElementById("buildBtn");
    const stopBtn = document.getElementById("stopBtn");
    const jobIdText = document.getElementById("jobIdText");
    const statusBadge = document.getElementById("statusBadge");
    const elapsedText = document.getElementById("elapsedText");
    const filesText = document.getElementById("filesText");
    const dlArea = document.getElementById("dlArea");
    const logBox = document.getElementById("logBox");

    let pollTimer = null;
    let pollStartedAt = 0;

    function pushLog(msg) {
      const ts = new Date().toISOString();
      logBox.textContent += `[${ts}] ${msg}\n`;
      logBox.scrollTop = logBox.scrollHeight;
    }

    function setBadge(status) {
      statusBadge.className = "badge";
      if (status === "queued" || status === "running") {
        statusBadge.classList.add("running");
      } else if (status === "done") {
        statusBadge.classList.add("done");
      } else if (status === "failed") {
        statusBadge.classList.add("failed");
      }
      statusBadge.textContent = status;
    }

    function stopPolling() {
      if (pollTimer !== null) {
        clearInterval(pollTimer);
        pollTimer = null;
      }
      stopBtn.disabled = true;
      buildBtn.disabled = false;
      pushLog("[LOG] POLL: stopped");
    }

    function renderDownloadLink(data) {
      dlArea.innerHTML = "";
      const zipPath = data.zip_path || (data.result ? `D:/user/file/dl/${data.result}` : "");
      if (!zipPath) return;
      const url = `/files/download?path=${encodeURIComponent(zipPath)}`;
      const a = document.createElement("a");
      a.href = url;
      a.textContent = `📥 ZIPをダウンロード (${data.result || zipPath})`;
      a.setAttribute("download", "");
      dlArea.appendChild(a);
      if (Array.isArray(data.files) && data.files.length > 0) {
        filesText.textContent = `同梱ファイル: ${data.files.join(", ")}`;
      }
      pushLog(`[LOG] DL_READY: ${url}`);
    }

    async function pollStatus(jobId) {
      const sec = Math.floor((Date.now() - pollStartedAt) / 1000);
      elapsedText.textContent = `${sec}s`;

      try {
        const res = await fetch(`/wasm/build/status/${encodeURIComponent(jobId)}`, { cache: "no-store" });
        const data = await res.json();
        const st = data.status || `http_${res.status}`;
        setBadge(st);
        pushLog(`[LOG] POLL (${res.status}): job=${jobId} status=${st}`);

        if (st === "done") {
          stopPolling();
          renderDownloadLink(data);
        } else if (st === "failed") {
          stopPolling();
          pushLog(`[LOG] ERROR: ${JSON.stringify(data)}`);
        }
      } catch (err) {
        pushLog(`[LOG] POLL_ERR: ${err.message}`);
      }
    }

    uploadBtn.addEventListener("click", async () => {
      const files = fileInput.files;
      if (!files || files.length === 0) {
        pushLog("[LOG] WARN: ファイルが選択されていないぞ！");
        return;
      }
      const fd = new FormData();
      for (const f of files) {
        fd.append("file", f, f.name);
      }

      uploadBtn.disabled = true;
      pushLog(`[LOG] UPLOAD: sending ${files.length} file(s)...`);
      try {
        const res = await fetch("/files/upload", { method: "POST", body: fd });
        const text = await res.text();
        pushLog(`[LOG] RESULT (${res.status}): ${text}`);
        const json = JSON.parse(text);
        const hashes = Object.values(json);
        if (hashes.length > 0) {
          hashInput.value = hashes[hashes.length - 1];
          pushLog(`[LOG] HASH_SET: ${hashInput.value}`);
        }
      } catch (err) {
        pushLog(`[LOG] UPLOAD_ERR: ${err.message}`);
      } finally {
        uploadBtn.disabled = false;
      }
    });

    buildBtn.addEventListener("click", async () => {
      const digest = hashInput.value.trim();
      const extraOp = opInput.value.trim();
      if (!digest) {
        pushLog("[LOG] WARN: ハッシュが空だぞ！");
        return;
      }

      const fullOp = `${digest} ${extraOp}`.trim();
      dlArea.innerHTML = "";
      filesText.textContent = "";
      buildBtn.disabled = true;
      stopBtn.disabled = false;
      setBadge("submitting");
      pollStartedAt = Date.now();
      elapsedText.textContent = "0s";

      pushLog(`[LOG] BUILD_START: op=${fullOp}`);
      try {
        const res = await fetch("/wasm/build/start", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ op: fullOp }),
        });
        const data = await res.json();
        pushLog(`[LOG] START_RES (${res.status}): ${JSON.stringify(data)}`);

        if (!data.job_id) {
          stopPolling();
          setBadge("failed");
          return;
        }
        jobIdText.textContent = data.job_id;
        setBadge(data.status || "queued");

        await pollStatus(data.job_id);
        pollTimer = setInterval(() => pollStatus(data.job_id), 2500);
      } catch (err) {
        pushLog(`[LOG] START_ERR: ${err.message}`);
        stopPolling();
        setBadge("failed");
      }
    });

    stopBtn.addEventListener("click", stopPolling);
  </script>
</body>
</html>"""
        return Response(html, status=200, mimetype="text/html; charset=utf-8")

    if "file" not in request.files:
        return jsonify({"error": "file is required"}), 400
    up = request.files["file"]
    base_proxy_url = get_base_proxy_url().rstrip("/")
    print(f"[LOG] FRONT: POST /files/upload -> {base_proxy_url}/up file={up.filename}", flush=True)
    try:
        files = {"file": (up.filename, up.stream.read(), up.mimetype or "application/octet-stream")}
        r = requests.post(f"{base_proxy_url}/up", files=files, timeout=60)
        r.raise_for_status()
        return jsonify(r.json()), r.status_code
    except Exception as e:
        print(f"[LOG] FRONT: /files/upload 失敗 -> {e}", flush=True)
        return jsonify({"error": "upload relay failed", "details": str(e)}), 502


@app.route("/files/download", methods=["GET"])
def front_files_download():
    raw_path = request.args.get("path", "").strip()
    if not raw_path:
        return jsonify({"error": "path is required"}), 400
    base_proxy_url = get_base_proxy_url().rstrip("/")
    print(f"[LOG] FRONT: GET /files/download -> {base_proxy_url}/dl path={raw_path}", flush=True)
    try:
        r = requests.get(f"{base_proxy_url}/dl", params={"path": raw_path}, stream=True, timeout=60)
        r.raise_for_status()
        headers = {}
        if "Content-Disposition" in r.headers:
            headers["Content-Disposition"] = r.headers["Content-Disposition"]
        return Response(
            r.iter_content(chunk_size=65536),
            status=r.status_code,
            mimetype=r.headers.get("Content-Type", "application/octet-stream"),
            headers=headers,
        )
    except Exception as e:
        print(f"[LOG] FRONT: /files/download 失敗 -> {e}", flush=True)
        return jsonify({"error": "download relay failed", "details": str(e)}), 502


import time
from flask import jsonify, request
import requests


# wasm_proxy_bp = Blueprint("wasm_proxy", __name__)

PROXY_TIMEOUT_SEC = 15
_LAST_BACKEND_BASE = None

# wasm_proxy_bp = app

def log_proxy(tag: str, msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] [LOG] {tag}: {msg}", flush=True)


def _backend_url(path: str) -> str:
    base = get_backend_base_url().rstrip("/")
    return f"{base}/{path.lstrip('/')}"


@app.route("/wasm/build/start", methods=["GET", "POST"])
def proxy_wasm_build_start():
    option = (request.args.get("op") or (request.get_json(silent=True) or {}).get("op") or "").strip()
    if not option:
        log_proxy("WASM_START", "status=400 reason=missing_op")
        return jsonify({"error": "op is required"}), 400

    target = _backend_url("/emcc/start")
    log_proxy("WASM_START", f"target={target} op={option}")

    try:
        resp = requests.post(
            target,
            json={"op": option},
            timeout=PROXY_TIMEOUT_SEC,
        )
        log_proxy("WASM_START", f"status={resp.status_code} job_payload={resp.text[:300]}")
        try:
            payload = resp.json()
        except ValueError:
            payload = {"raw": resp.text}
        return jsonify(payload), resp.status_code
    except requests.Timeout:
        log_proxy("WASM_START", "status=504 reason=backend_timeout")
        return jsonify({"error": "backend start timeout"}), 504
    except requests.RequestException as e:
        log_proxy("WASM_START", f"status=502 reason={e}")
        return jsonify({"error": "backend request failed", "details": str(e)}), 502


@app.route("/wasm/build/status/<job_id>", methods=["GET"])
def proxy_wasm_build_status(job_id: str):
    if not job_id or not job_id.replace("-", "").isalnum():
        log_proxy("WASM_STATUS", f"status=400 invalid_job_id={job_id}")
        return jsonify({"error": "invalid job_id"}), 400

    target = _backend_url(f"/emcc/status/{job_id}")
    log_proxy("WASM_STATUS", f"target={target}")

    try:
        resp = requests.get(
            target,
            timeout=PROXY_TIMEOUT_SEC,
        )
        log_proxy("WASM_STATUS", f"status={resp.status_code} job_id={job_id}")
        try:
            payload = resp.json()
        except ValueError:
            payload = {"raw": resp.text}
        return jsonify(payload), resp.status_code
    except requests.Timeout:
        log_proxy("WASM_STATUS", f"status=504 reason=backend_timeout job_id={job_id}")
        return jsonify({"error": "backend status timeout", "job_id": job_id}), 504
    except requests.RequestException as e:
        log_proxy("WASM_STATUS", f"status=502 reason={e} job_id={job_id}")
        return jsonify({"error": "backend request failed", "details": str(e)}), 502


@app.route("/AssetStudio", methods=["GET", "POST"])
def front_assets_extract():
    op = request.values.get("op", "").strip()
    base_proxy_url = get_base_proxy_url().rstrip("/")
    params = {"op": op} if op else {}
    print(f"[LOG] FRONT: /assets/extract -> {base_proxy_url}/ASC op={op or '(help)'}", flush=True)
    try:
        r = requests.get(f"{base_proxy_url}/ASC", params=params, timeout=180)
        r.raise_for_status()
        return jsonify(r.json()), r.status_code
    except Exception as e:
        print(f"[LOG] FRONT: /assets/extract 失敗 -> {e}", flush=True)
        return jsonify({"error": "asset extract relay failed", "details": str(e)}), 502


@app.route("/ai/ask", methods=["POST"])
def front_ai_ask():
    body = request.get_json(silent=True) or {}
    base_proxy_url = get_base_proxy_url().rstrip("/")
    print(f"[LOG] FRONT: POST /ai/ask -> {base_proxy_url}/ask", flush=True)
    try:
        r = requests.post(f"{base_proxy_url}/ask", json=body, timeout=180)
        r.raise_for_status()
        return jsonify(r.json()), r.status_code
    except Exception as e:
        print(f"[LOG] FRONT: /ai/ask 失敗 -> {e}", flush=True)
        return jsonify({"error": "ai ask relay failed", "details": str(e)}), 502

# ========================================================
# 🗺️ 画面表示 & 命令発射ルート: /yt-dlps
# ========================================================
@app.route('/yt-dlps', methods=['GET'])
def show_control_panel():
    # 既存の初期化処理
    # hkkkk() 
    
    video_url = request.args.get('url')
    if not video_url:
        print("[LOG] ACTION: コントロールパネルへ接続。yt-dlps.html を展開。")
        return render_template('yt-dlps.html')

    print(f"[LOG] ACTION: 統合要求を受信！ ターゲット: {video_url}")

    try:
        # 最新のURLをGitHub APIから取得（キャッシュレス）
        base_proxy_url = get_base_proxy_url()
        print(f"[LOG] SUCCESS: スマホ基地の現在地を特定 -> {base_proxy_url}")
    except Exception as e:
        print(f"[LOG] ERROR: 基地解決失敗。詳細: {str(e)}")
        return jsonify({"error": "Failed to resolve proxy URL", "details": str(e)}), 500

    # JSONデータを直接取得するためのエンドポイント
    target_api_url = f"{base_proxy_url}/json"
    
    try:
        # 基地へ動画URLを投げ、帰ってきたJSONをそのまま保持する
        proxy_response = requests.get(target_api_url, params={"url": video_url}, timeout=15)
        proxy_response.raise_for_status()
        
        # 基地から帰ってきた生のJSONデータ
        data = proxy_response.json()
        
        print(f"[LOG] SUCCESS: スマホ基地からデータを強奪しました！")
        
        # HTML（またはJS側）で表示するためにJSONをそのまま返す
        # これにより、フロントエンド側で受け取ったデータを即座にDOMに流し込める
        return jsonify(data), 200

    except requests.exceptions.RequestException as e:
        print(f"[LOG] ERROR: 通信リレー失敗。詳細: {str(e)}")
        return jsonify({"error": "Failed to extract data from proxy", "details": str(e)}), 502


@app.route('/yt-dlпps', methods=['GET'])
def show_control_paкnel():
    hkkkk()
    video_url = request.args.get('url')
    if not video_url:
        print("[LOG] ACTION: クライアントがコントロールパネルにアクセス。yt-dlps.html を展開します。")
        return render_template('yt-dlps.html')

    # 🌟 前回の汚染原因（URL末尾の余計なオプション）を完全に排除したクリーン送信！
    print(f"[LOG] ACTION [/yt-dlps]: 統合要求（命令発射）を受信！ ターゲット動画URL: {video_url}")

    try:
        base_proxy_url = get_base_proxy_url()
        print(f"[LOG] SUCCESS: 最新のスマホ基地URLの自動特定に成功！ -> {base_proxy_url}")
    except Exception as e:
        print(f"[LOG] ERROR: GitHubからの基地URL解決に失敗しました。詳細: {str(e)}")
        return jsonify({"error": "Failed to resolve proxy URL from GitHub", "details": str(e)}), 500

    target_api_url = f"{base_proxy_url}/json"
    print(f"[LOG] ACTION: 特定したスマホ基地のAPIへ通信をリレーします -> {target_api_url}")

    try:
        proxy_response = requests.get(target_api_url, params={"url": video_url}, timeout=10)
        print(f"[LOG] SUCCESS: スマホ基地からタスクIDを分取りました！ステータスコード: {proxy_response.status_code}")
        return jsonify(proxy_response.json()), proxy_response.status_code
    except requests.exceptions.RequestException as e:
        print(f"[LOG] ERROR: スマホ基地への転送通信に失敗しました。詳細: {str(e)}")
        return jsonify({"error": "Failed to communicate with proxy base", "details": str(e)}), 502









import os
import requests
from flask import Flask, request, redirect, render_template_string, session
import urllib.parse


@app.route('/login')
def GoogleSignIn():
    google_auth_url = "https://accounts.google.com/o/oauth2/v2/auth"
    params = {
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "consent"
    }
    auth_url = f"{google_auth_url}?{urllib.parse.urlencode(params)}"
    
    html = f"""
    <!DOCTYPE html>
    <html lang="ja">
    <head>
        <meta charset="UTF-8">
        <title>OAuth Login Test</title>
    </head>
    <body style="font-family: sans-serif; text-align: center; margin-top: 50px;">
        <h1>Gemini programming隊 ログイン司令室</h1>
        <p>Googleアカウントでログインして、自分の詳細情報を取得しよう！</p>
        <a href="{auth_url}" style="display: inline-block; padding: 12px 24px; background: #4285F4; color: white; text-decoration: none; border-radius: 4px; font-weight: bold;">Googleでログインする</a>
    </body>
    </html>
    """
    ### """
    return render_template_string(html)



@app.route('/shortcuts')
def oauth_callback():
    code = request.args.get('code')
    if not code:
        return "エラー: 認証コードが見つかりません。", 400

    # 1. 認可コードをアクセストークン＆リフレッシュトークンに交換
    token_url = "https://oauth2.googleapis.com/token"
    payload = {
        "code": code,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uri": REDIRECT_URI,
        "grant_type": "authorization_code"
    }
    
    token_res = requests.post(token_url, data=payload)
    token_data = token_res.json()
    
    access_token = token_data.get("access_token")
    refresh_token = token_data.get("refresh_token", "") # 初回ログイン時などに取得できる
    if not access_token:
        return f"トークンの取得に失敗しました: {token_data}", 400

    # 2. ユーザー情報を取得
    userinfo_url = "https://www.googleapis.com/oauth2/v2/userinfo"
    headers = {"Authorization": f"Bearer {access_token}"}
    userinfo_res = requests.get(userinfo_url, headers=headers)
    user_info = userinfo_res.json()

    user_name = user_info.get("name", "名無し隊員")
    user_email = user_info.get("email", "不明")
    user_picture = user_info.get("picture", "")

    # 3. ショートカットに渡すデータをすべてJSONオブジェクトにまとめる
    user_data_dict = {
        "name": user_name,
        "email": user_email,
        "picture": user_picture,
        "access_token": access_token,
        "refresh_token": refresh_token
    }
    
    # Pythonの辞書を綺麗なJSON文字列に変換
    json_string = json.dumps(user_data_dict, ensure_ascii=False)

    shortcut_name = "OAuth"
    # inputパラメータにJSON文字列をそのままURLエンコードして乗せる
    target_url = f"shortcuts://run-shortcut?name={urllib.parse.quote(shortcut_name)}&input={urllib.parse.quote(json_string)}"

    picture_tag = f'<img src="{user_picture}" width="100" style="border-radius: 50%;">' if user_picture else ''

    html_content = """
    <!DOCTYPE html>
    <html lang="ja">
    <head>
        <meta charset="UTF-8">
        <title>ログイン成功 - ショートカットへ転送</title>
        <meta http-equiv="refresh" content="3;url=__TARGET_URL__">
    </head>
    <body style="font-family: sans-serif; text-align: center; margin-top: 50px;">
        <h1>ログイン成功！ようこそ、__USER_NAME__ 隊員！🎉</h1>
        __PICTURE_TAG__
        <p>メールアドレス: <b>__USER_EMAIL__</b></p>
        <p style="color: green; font-weight: bold;">🔑 アクセス＆リフレッシュトークン入りJSONをショートカットへ送信中...</p>
        <p>3秒後にショートカットアプリ（OAuth）へ自動転送します...</p>
        <p><a href="__TARGET_URL__">今すぐショートカットを起動する</a></p>
        <script>
            setTimeout(function() {
                window.location.href = "__TARGET_URL__";
            }, 2000);
        </script>
    </body>
    </html>
    """
    
    html_content = html_content.replace("__TARGET_URL__", target_url)
    html_content = html_content.replace("__USER_NAME__", user_name)
    html_content = html_content.replace("__USER_EMAIL__", user_email)
    html_content = html_content.replace("__PICTURE_TAG__", picture_tag)

    return render_template_string(html_content)
# """





import base64
import json
import subprocess
from flask import Flask, jsonify, request



def missionLog(status, message):
    print(f"[{status}] 🚀 {message}")


@app.route("/jq", methods=["POST"])
def run_jq():
    jq_query = request.headers.get("X-Jq-Query", ".")
    
    try:
        req_json = request.get_json(force=True)
        base64_str = req_json.get("data", "")
        if not base64_str and isinstance(req_json, str):
            base64_str = req_json
            
        decoded_bytes = base64.b64decode(base64_str)
        json_data = json.loads(decoded_bytes.decode("utf-8"))
        
        # クエリ実行
        result = evaluate_jq_query(json_data, jq_query)
        
        # ★余計なラップをせず、結果のオブジェクト・文字列をそのまま返す！
        # ★ インデント付き（綺麗に整形）して返す
        formatted_json_str = json.dumps(result, ensure_ascii=False, indent=2)
        return formatted_json_str, 200, {"Content-Type": "application/json"}

        
    except Exception as e:
        return jsonify({"error": str(e)}), 400









# ========================================================
# 📡 進捗ログ中継ルート: /yt-dlps-status
# ========================================================
def extractss_video_id(url):
    # 隊員が提示してくれた正規表現パターン（11桁のIDをキャプチャするグループ）
    pattern = r'(?:https?:\/\/(?:www\.|m\.)?(?:youtube\.com|youtu\.be|youtubeeducation\.com)\/(?:(?:watch\?v=|embed\/|v\/|shorts\/|live\/)|(?:[^\/\n\s]+\/\S+\/|(?:v|e(?:mbed)?)\/|\S*?[?&]v=))|https?:\/\/youtu\.be\/)([a-zA-Z0-9_-]{11})'
    
    # 正規表現で検索
    match = re.search(pattern, url)
    
    if match:
        # キャプチャグループの1番目（最後のカッコ部分）からIDを取得
        video_id = match.group(1)
        # 値が変わる・決まるタイミングなのでmissionLog風に出力！
        print(f"[missionLog] ACTION: 動画IDの抽出に成功しました！ URL: {url} -> ID: {video_id} 🎯")
        return video_id
    else:
        print(f"[missionLog] WARNING: 動画IDが見つかりませんでした。 URL: {url} ❓")
        return None





@app.route('/yt-dlps-j', methods=['GET'])
def yt_json_command():
    video_id = request.args.get('v')
    Ural = request.args.get('url')
    hkkkk()
    
    if not video_id:
        if not Ural:
            return jsonify({"error": "Video ID or yt-url is required"}), 400
        video_id = extractss_video_id(Ural)
        if not video_id:
            return jsonify({"error": "Invalid YouTube URL"}), 400

    print("[LOG] ACTION [/yt-dlps-json]: フロントからの爆破要求を受信。スマホ基地へリレーします。 🔥")
    URL = f"https://www.youtube.com/watch?v={video_id}"
    
    try:
        base_proxy_url = get_base_proxy_url()
        # パスを /json に修正！
        target_remove_url = f"{base_proxy_url}/json?url={URL}"
        print(f"[missionLog] ACTION: リクエストを送信します -> {target_remove_url} 🚀")
        
        # タイムアウトも念のため30秒に延長！
        proxy_response = requests.get(target_remove_url, params={"t": os.urandom(4).hex()}, timeout=30)
        
        # 値（レスポンスの生テキスト）をログに出力して中身を暴く！
        print(f"[missionLog] STATUS: スマホ基地からのステータスコード: {proxy_response.status_code} 📊")
        print(f"[missionLog] TEXT: スマホ基地からの生の返答内容 ↓\n{proxy_response.text}\n▲ここまで")

        # 相手が正常（200番代）かつ、JSONを返してきているかチェック
        try:
            response_json = proxy_response.json()
            return jsonify(response_json), proxy_response.status_code
        except Exception as json_err:
            print(f"[missionLog] ERROR: JSONとしての解析に失敗しました。生テキストを確認してください。 ❌")
            return jsonify({
                "success": False, 
                "error": "スマホ基地からの返答がJSONではありませんでした。",
                "raw_response": proxy_response.text[:200] # 最初の200文字だけフロントに返す
            }), 502
        
    except Exception as e:
        print(f"[missionLog] ERROR: 通信エラーが発生しました。 原因: {str(e)} 💥")
        return jsonify({"success": False, "error": str(e)}), 502






@app.route('/yt-dlps-status', methods=['GET'])
def relay_task_status():
    task_id = request.args.get('id')
    if not task_id:
        return jsonify({"error": "Task ID is required"}), 400

    try:
        base_proxy_url = get_base_proxy_url()
        target_status_url = f"{base_proxy_url}/video"
        proxy_response = requests.get(target_status_url, params={"id": task_id, "t": os.urandom(4).hex()}, timeout=5)
        
        try:
            status_data = proxy_response.json()
            return jsonify(status_data), proxy_response.status_code
        except Exception:
            raw_text = proxy_response.text
            inferred_status = "downloading"
            if "100%" in raw_text or "Destination:" in raw_text:
                inferred_status = "complete"
                
            return jsonify({
                "status": inferred_status,
                "log": raw_text
            }), 200
        
    except Exception as e:
        return jsonify({"error": "Internal server error in relay", "details": str(e), "status": "error"}), 200

# ========================================================
# 💥 爆破命令中継ルート: /yt-dlps-remove
# ========================================================
@app.route('/yt-dlps-remove', methods=['GET'])
def relay_remove_command():
    print("[LOG] ACTION [/yt-dlps-remove]: フロントからの爆破要求を受信。スマホ基地へリレーします。")
    try:
        base_proxy_url = get_base_proxy_url()
        target_remove_url = f"{base_proxy_url}/remove"
        proxy_response = requests.get(target_remove_url, params={"t": os.urandom(4).hex()}, timeout=5)
        return jsonify(proxy_response.json()), proxy_response.status_code
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 502

# ========================================================
# 🎬 🌟【FFmpeg完全抹消】動画ストリーミング直通ルート: /yt-dlps-watch
# ========================================================
@app.route('/yt-dlps-watch', methods=['GET'])
def relay_video_stream():
    task_id = request.args.get('id')
    if not task_id:
        return "Task ID is required", 400

    print(f"[LOG] ACTION [/yt-dlps-watch]: 透過ストリーム要求。タスクID: {task_id}")

    try:
        base_proxy_url = get_base_proxy_url()
        target_watch_url = f"{base_proxy_url}/watch"
        
        # スマホ基地のH.264工場で完成したmp4をそのまま取得！
        raw_video_response = requests.get(target_watch_url, params={"id": task_id}, stream=True)
        raw_video_response.raise_for_status()
        
        print(f"[LOG] SUCCESS: スマホ基地からH.264完成品を受信。ブラウザへ直接透過中継開始！")
        
        # 変換処理を一切挟まず、受け取ったデータをそのままレスポンスとして流し込む（超軽量！）
        return Response(
            raw_video_response.iter_content(chunk_size=1024*1024), 
            content_type='video/mp4'
        )

    except Exception as e:
        print(f"[LOG] ERROR [/yt-dlps-watch]: 中継失敗。詳細: {str(e)}")
        return f"Streaming Proxy Error: {str(e)}", 502







   











import os
import trimesh
from shapely.geometry import Polygon



# ログ出力用関数（隊の規律：値の変化やアクションを必ずログに残す！）
def mission_log(log_type, message):
    print(f"[{log_type}] {message}")

# 日本語フォントのパス（環境に合わせて書き換えてね！）
# 例: 'NotoSansJP-Regular.ttf' や Windowsなら 'C:/Windows/Fonts/msgothic.ttc' など
FONT_PATH = "NotoSansJP-Regular.ttf" 

HTMLhh_TEMPLATE = """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="文字を3D OBJに変換するシステム">
    <meta name="author" content="Gemini programming隊">
    <title>文字3D OBJジェネレーター</title>
    <style>
        body { font-family: sans-serif; background: #f0f0f0; padding: 20px; text-align: center; }
        .container { background: white; padding: 30px; border-radius: 10px; display: inline-block; box-shadow: 0 0 10px rgba(0,0,0,0.1); }
        input[type="text"] { font-size: 18px; padding: 5px; width: 50px; text-align: center; }
        input[type="submit"] { font-size: 18px; padding: 5px 15px; background: #007bff; color: white; border: none; border-radius: 5px; cursor: pointer; }
    </style>
</head>
<body>
    <div class="container">
        <h1>文字3D OBJジェネレーター 🚀</h1>
        <p>立体化したいひらがなや漢字を一文字入力してね！</p>
        <form action="/generate" method="GET">
            <input type="text" name="text" value="あ" maxlength="1" required>
            <br><br>
            <input type="submit" value="OBJファイルを生成してダウンロード">
        </form>
    </div>
</body>
</html>
"""

@app.route('/moji')
def index():
    return render_template_string(HTMLhh_TEMPLATE)

@app.route('/generate')
def generate_obj():
    # クエリパラメータから文字を取得（デフォルトは「あ」）
    target_text = request.args.get('text', 'あ')
    mission_log("ACTION", f"3D化リクエストを受信: 文字 = '{target_text}'")

    # バリデーション
    if not target_text:
        mission_log("ERROR", "文字が指定されていません。")
        return "文字を指定してください。", 400

    if not os.path.exists(FONT_PATH):
        mission_log("ERROR", f"フォントファイルが見つかりません: {FONT_PATH}")
        return f"サーバー側にフォントファイル ({FONT_PATH}) が見つかりません。配置してください。", 500

    output_filename = f"text_{target_text}.obj"

    try:
        mission_log("PROCESS", f"フォント '{FONT_PATH}' から2Dアウトラインを抽出中...")
        
        # trimeshのフォント機能を使って、文字の2Dパス（輪郭）を作成
        # 内部的にmatplotlibやfontToolsを使用してフォントからパスを抽出します
        mesh_2d = trimesh.creation.text_to_path(target_text, font=FONT_PATH)
        
        mission_log("PROCESS", "2Dパスの抽出成功。立体化（押し出し厚み: 10.0）を実行中...")
        
        # 2Dの輪郭をZ軸方向に「押し出し(extrude)」して3Dメッシュにする
        # 厚み（height）は 10.0 に設定
        mesh_3d = mesh_2d.extrude(height=10.0)
        
        # 座標の重心を原点(0, 0, 0)に移動させて扱いやすくする
        mesh_3d.vertices -= mesh_3d.center_mass
        
        mission_log("PROCESS", f"3Dメッシュ生成完了。ファイルを書き込み中: {output_filename}")
        
        # OBJ形式で一時保存
        mesh_3d.export(output_filename, file_type='obj')
        
        mission_log("SUCCESS", f"OBJファイルの書き出しに成功しました！ 隊員へ転送します。")
        
        # 生成したファイルをユーザーにダウンロードさせる
        return send_file(output_filename, as_attachment=True)

    except Exception as e:
        mission_log("FATAL_ERROR", f"3Dオブジェクト生成中に致命的なエラーが発生: {str(e)}")
        return f"エラーが発生しました: {str(e)}", 500



UPLOAD_FOLDER = '/tmp'
# アップロードファイルを一時的に保存するフォルダ設定UPLOAD_FOLDER = '/tmp'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

print(f"[LOG] ファイル保存先をVercel対応のテンポラリに設定しました: {UPLOAD_FOLDER}")

# 起動時に一時保存用フォルダがなければ作成
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
    print(f"[LOG] アップロード用フォルダを作成しました: {UPLOAD_FOLDER}")

@app.route('/3d1')
def obj_index():
    print("[LOG] トップページ(HTML)が要求されました。")
    # templates/index.html をレンダリングして返す
    return render_template('objTo3mf.html')

@app.route('/objTo3mf', methods=['POST'])
def handle_trimesh():
    print("[LOG] /objTo3mf へPOSTリクエストを受信しました(trimeshエンジン)")
    
    if 'file' not in request.files:
        print("[LOG] エラー: リクエストにファイルが含まれていません。")
        return "ファイルがありません", 400
        
    file = request.files['file']
    if file.filename == '':
        print("[LOG] エラー: ファイル名が空です。")
        return "ファイルが選択されていません", 400

    if file:
        # ファイル名を安全な形に整形
        filename = secure_filename(file.filename)
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        # ログ: 値の変更（保存パスの決定）
        print(f"[LOG] OBJファイルを一時保存します: {input_path}")
        file.save(input_path)
        
        # 出力用3MFのファイルパスを決定
        base_name, _ = os.path.splitext(filename)
        output_filename = f"{base_name}_trimesh.3mf"
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
        print(f"[LOG] 変換後の出力パスを決定しました: {output_path}")
        
        # trimeshで変換処理
        success = convert_obj_to_3mf(input_path, output_path)
        
        if success:
            print(f"[LOG] 変換成功。ユーザーに3MFファイルを送信（ダウンロード）します。")
            return send_file(output_path, as_attachment=True, download_name=output_filename)
        else:
            print("[LOG] 変換失敗のため、エラーを返します。")
            return "trimeshでの変換に失敗しました。", 500

@app.route('/ms', methods=['POST'])
def handle_meshlab():
    print("[LOG] /ms へPOSTリクエストを受信しました(PyMeshLabエンジン)")
    
    if 'file' not in request.files:
        print("[LOG] エラー: リクエストにファイルが含まれていません。")
        return "ファイルがありません", 400
        
    file = request.files['file']
    if file.filename == '':
        print("[LOG] エラー: ファイル名が空です。")
        return "ファイルが選択されていません", 400

    if file:
        filename = secure_filename(file.filename)
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        print(f"[LOG] OBJファイルを一時保存します: {input_path}")
        file.save(input_path)
        
        base_name, _ = os.path.splitext(filename)
        output_filename = f"{base_name}_meshlab.3mf"
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
        print(f"[LOG] 変換後の出力パスを決定しました: {output_path}")
        
        # PyMeshLabで変換処理
        success = ms(input_path, output_path)
        
        if success:
            print(f"[LOG] 変換成功。ユーザーに3MFファイルを送信（ダウンロード）します。")
            return send_file(output_path, as_attachment=True, download_name=output_filename)
        else:
            print("[LOG] 変換失敗のため、エラーを返します。")
            return "PyMeshLabでの変換に失敗しました。", 500

 


# ==============================================================================
# 🪪 作戦バージョン明記
# ==============================================================================
VERSION_TAG = "v7.3.5 - 文字列長精密同期・本陣強襲作戦"
def command():  
    subprocess.run("bash run_so.sh", shell=True)
    subprocess.run("apt install libibverbs1", shell=True)


# --- 🌁 JPypeによるJava仮想マシンの召喚 ---
print(f"[*] 【JVM】Java仮想マシンの召喚シーケンスを開始します...")
try:
    import jpype
    import jpype.imports
    from jpype.types import *

    jvm_path = jpype.getDefaultJVMPath()
    
    # 📱 Termux環境に合わせたパスの動的確保
    home_dir = os.environ.get("HOME", "/")
    jar_dir = os.path.join(home_dir, "we_so_test", "jar_files")
    
    classpath_args = []
    
    if os.path.exists(jar_dir):
        files = os.listdir(jar_dir)
        print(f"[*] 【JVM】格納庫 [{jar_dir}] から {len(files)} 個のJARファイルを検知。")
        for f in files:
            if f.endswith(".jar"):
                classpath_args.append(os.path.join(jar_dir, f))
    else:
        print(f"[!] 【WARNING】格納庫 [{jar_dir}] が見つかりません！")

    if not jpype.isJVMStarted():
        # クラスパスを配列で安全に引き渡してJVM起動
        jpype.startJVM(jvm_path, convertStrings=True, classpath=classpath_args)
        print(f"[+] 【SUCCESS】🔥 変換済みJAR群を抱えた本物JVMの降臨に完全成功！！！")
except Exception as e:
    print(f"[!] 【CRITICAL ERROR】JVMの起動に失敗しました: {e}")
    #sys.exit(1)

# --- 🤝 C言語ハニーポット(JNI)への本物Java連携ブリッジ ---
def py_find_class_bridge(class_name_bytes):
    try:
        class_name = class_name_bytes.decode('utf-8')
        java_style_name = class_name.replace('/', '.')
        
        print(f"    [Python Bridge] 🔎 JPypeでJAR内から「{java_style_name}」を実体化します...")
        
        real_java_class = jpype.JClass(java_style_name)
        
        raw_handle_address = 0
        # 第1系統: JPype内部のネイティブJavaクラスハンドルを取得
        if hasattr(real_java_class, '_jclass'):
            raw_handle_address = id(real_java_class._jclass)
            print(f"    [Python Bridge] 🎯 第1系統 (_jclass) から存在確認番地を確保: {hex(raw_handle_address)}")
        
        # 第2系統: ラッパーオブジェクトのIDを代替番地として確保
        if raw_handle_address == 0:
            raw_handle_address = id(real_java_class)
            print(f"    [Python Bridge] 🎯 第2系統 (Wrapper ID) から存在確認番地を確保: {hex(raw_handle_address)}")
            
        return raw_handle_address

    except Exception as e:
        print(f"    [Python Bridge] ⚠️ クラスの検出、またはポインタの抽出に失敗: {e}")
        return 0

# 💥 【防衛壁】Python側コールバックがGC（ゴミ箱）に回収されないようグローバルに完全固定
CALLBACK_FUNC_TYPE = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_char_p)
py_callback_handle = CALLBACK_FUNC_TYPE(py_find_class_bridge)

main_lib = None
stub_lib = None
fake_vm_ptr_address = None

# --- 🧪 ハニーポットの装填 ---
print(f"\n[*] 【JNI】ハニーポットおよびメインローダーの安全装填シーケンスを開始...")
try:
    print(f"[*] 【JNI】ハニーポットシールド（libstub.so）を装填中...")
    # RTLD_GLOBAL を指定することで、メインSO側からのシンボル参照をハニーポットへ引き付ける
    stub_lib = ctypes.CDLL("./libstub.so", mode=ctypes.RTLD_GLOBAL)
    
    # init_jni_ecosystem の戻り値は JavaVM** のエミュレートアドレス
    stub_lib.init_jni_ecosystem.argtypes = []
    stub_lib.init_jni_ecosystem.restype = ctypes.c_void_p
    fake_vm_ptr_address = stub_lib.init_jni_ecosystem()
    
    # 逆探知用コールバック関数を登録
    stub_lib.register_py_find_class_callback.argtypes = [CALLBACK_FUNC_TYPE]
    stub_lib.register_py_find_class_callback.restype = None
    stub_lib.register_py_find_class_callback(py_callback_handle)
    print(f"[+] 【JNI】ハニーポット完全展開！同期用アドレス: {hex(fake_vm_ptr_address)}")

    print(f"[*] 🛡️ 【奇襲配置】ローダー艦 libmain.so の安全ロードを実行します...")
    main_lib = ctypes.CDLL("./libmain.so", mode=ctypes.RTLD_GLOBAL)
    print(f"[+] 🛡️ 【SUCCESS】全艦隊、自爆トラップを完全スルーしてメモリ結合に成功！！！")

except Exception as e:
    print(f"[!] 【JNI ERROR】安全ロードフェーズで致命的な障害が発生しました: {e}")
    #sys.exit(1)

# --- 🌐 Flaskエンドポイント制御 ---
@app.route('/start')
def start_so_logic():
    global main_lib, stub_lib, fake_vm_ptr_address
    print(f"\n[*] Webからの要求により JNI_OnLoad 起動シーケンスを開始... [Running: {VERSION_TAG}]")
    try:
        # 🎯 敵陣（libmain.so）の JNI_OnLoad の型署名を厳密定義
        jni_onload = main_lib.JNI_OnLoad
        jni_onload.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        jni_onload.restype = ctypes.c_int32
        
        print(f"[*] JNI_OnLoad 実行アタック！ (引数0: {hex(fake_vm_ptr_address)})")
        # 第1引数に構築した擬似JavaVMポインタを注入、第2引数(reserved)はNULL
        result_version = jni_onload(fake_vm_ptr_address, None)
        print(f"[+] 敵の JNI_OnLoad が無傷で生還！戻り値: {hex(result_version)}")
        
        # 💥 SLOT 219で無事に逆探知に成功していれば、退避した関数を呼び出す
        print(f"[*] ⚡️ 逆探知した NativeLoader.load() の追撃起動をハニーポットへ要請します...")
        try:
            stub_lib.execute_unity_load.argtypes = [ctypes.c_char_p]
            stub_lib.execute_unity_load.restype = None
            
            # C言語側にターゲットとなるライブラリ名を渡して強襲実行
            stub_lib.execute_unity_load(b"unity")
        except Exception as e:
            print(f"[!] ⚠️ 追撃起動中に制御エラーが発生: {e}")
        
        return f"MISSION PHASE 2 COMPLETE (Version: {hex(result_version)})"
    except Exception as e:
        print(f"[💥CRITICAL ERROR] JNI_OnLoad の実行中に大爆発: {e}")
        return "MISSION FAILED", 500


@app.route('/kyoshin_time', methods=['GET'])
def get_kyoshin_time():
    # 強震モニタ用に安定した「2秒前」の時刻を生成
    target_time = datetime.datetime.now() - datetime.timedelta(seconds=2)
    
    # URL生成に必要な各パーツをJSONで返す
    response_data = {
        "date_path": target_time.strftime("%Y%m%d"),          # 20260424
        "full_time": target_time.strftime("%Y%m%d%H%M%S"),    # 20260424154905
        "url": f"https://weather-kyoshin.west.edge.storage-yahoo.jp/RealTimeData/{target_time.strftime('%Y%m%d')}/{target_time.strftime('%Y%m%d%H%M%S')}.json"
    }
    
    # 隊長！時刻を生成したぞ！
    print(f"--- [LOG] 生成URL: {response_data['url']} ---")
    
    return jsonify(response_data)

# if __name__ == "__main__"
#     app.
# ルートの順番に関わらず、これに一致すれば最優先で通す

@app.route('/mmmkkkkyt', methods=['GET'], endpoint='yt_proxy')

def get_access_token():
    """GRT(Refresh Token)を使って最新のAccess Tokenを取得する"""
    url = "https://oauth2.googleapis.com/token"
    # 環境変数名は略称を使用
    payload = {
        "client_id": os.environ.get("GCI"),
        "client_secret": os.environ.get("GCS"),
        "refresh_token": os.environ.get("GRT"),
        "grant_type": "refresh_token"
    }
    res = requests.post(url, data=payload)
    token_data = res.json()
    
    # トークン更新のログを出力
    if "access_token" in token_data:
        print("[ACTION] Access Tokenを更新しました。")
    return token_data.get("access_token")
# --- 【真実】裏のロジック (UTC±0) ---
def get_real_key():
    now_utc = datetime.now(timezone.utc)
    day = now_utc.day
    # 偶数ならスラッシュ、奇数なら日本語
    if day % 2 == 0:
        return now_utc.strftime("%Y/%m/%d/%H")
    return f"{now_utc.year}年{now_utc.month:02}月{now_utc.day:02}日{now_utc.hour:02}時"

@app.route('/main.py', methods=['GET', 'POST'])
def main_py_stealth():
    # 1. Cookieチェック (meta?data=kakao があるか)
    # ※ JSON形式のCookie文字列として入ってくることを想定
    cookie_val = request.cookies.get('meta?data')
    print(f"cookie_check: {cookie_val}")

    # 2. Bodyチェック (JSON内に "start": "body" があるか)
    # ※ GETリクエストでもBodyを送ることは可能だが、POSTの方が確実
    req_data = request.get_json(silent=True) or {}
    start_signal = req_data.get('start')
    print(f"body_start_signal: {start_signal}")

    # 判定：CookieとBodyの両方が揃っている時だけ「本物」を返す
    if cookie_val == 'kakao' and start_signal == 'body':
        real_key = get_real_key()
        # XOR処理したと仮定してBase64で返す
        token = base64.b64encode(real_key.encode()).decode()
        return jsonify({
            "status": "authorized",
            "auth_blob": token,
            "msg": "Welcome to Gemini Programming Unit."
        })

    # 条件を満たさない（ブラウザで直接見た）場合は、例の「嘘コード」を流す
    dummy_python_code = """
from datetime import datetime, timedelta
import base64
from flask import Flask, request, Response
@app.route('/main.py', methods=['GET', 'POST'])
def get_auth_token():
    # 日本標準時(+9)を取得
    now_jst = datetime.utcnow() + timedelta(hours=9)
    day = now_jst.day
    
    if day % 2 == 0:
        key = now_jst.strftime("%Y/%m/%d/%H")
    else:
        key = f"{now_jst.year}年{now_jst.month:02}月{now_jst.day:02}日{now_jst.hour:02}時"
    
    token = base64.b64encode(key.encode()).decode()
    tokens = f"#{token}"
    return tokens

print(f"DEBUG: Current Token is {get_auth_token()}")
return Response(token, mimetype='text/x-python')
"""
    # Pythonコードとしてテキストで返す
    return Response(dummy_python_code, mimetype='text/x-python')
 

def _get_github_api_url(username: str) -> str:
    """ユーザー名に基づいて完全なGitHub API URLを生成する"""
    # 目的のパス: pokeque/{username}/save.json
    content_path = f"{GAME_FOLDER}/{username}/save.json"
    return GITHUB_BASE_URL + content_path

def _get_content_info(github_url: str) -> Union[Dict[str, Any], None]:
    """ファイルの現在のSHAを取得する"""
    response = requests.get(github_url, headers=HEADERS)
    if response.status_code == 200:
        return response.json()
    elif response.status_code == 404:
        return None # ファイルが存在しない
    else:
        response.raise_for_status()
        return None
     
# ----------------------------------------------------
# 1-1. Wasm解析ロジック (コア部分)
# ----------------------------------------------------



import wasmtime

def analyze_wasm_module(wasm_data: bytes) -> dict:
    """
    Wasmバイナリデータを解析し、Import情報、Export情報、Customセクションを抽出し、言語を推測する。
    
    Args:
        wasm_data (bytes): Wasmバイナリデータ
        
    Returns:
        dict: 解析結果
    """
    
    analysis_result = {
        "status": "failure",
        "language_guess": "Unknown",
        "imports": [],
        "exports": [],          
        "custom_sections": [],  
        "has_data_segments": False, 
        "error": None
    }
    
    try:
        # 1. StoreオブジェクトとEngineを作成
        engine = wasmtime.Engine()
        store = wasmtime.Store(engine)
        
        # 2. Wasmバイナリからモジュールをロード（解析）
        module = wasmtime.Module(store.engine, wasm_data) 
        
        # 3. Import情報の抽出 (言語推測の主要な手がかり)
        for imp in module.imports:
            # 互換性確保のため、module_name/module属性の有無をチェック
            module_name = getattr(imp, 'module_name', getattr(imp, 'module', ''))
            func_name = getattr(imp, 'name', '')
            
            imp_name = f"{module_name}.{func_name}"
            analysis_result["imports"].append(imp_name)

        # 4. Export情報の抽出 (外部から呼び出し可能なロジックの手がかり)
        for exp in module.exports:
            # ★修正済み: exp.typeのクラス名から型名を安全に抽出 ('MemoryType' object has no attribute 'kind'を回避)
            type_name = type(exp.type).__name__.replace('Type', '')
            
            exp_kind = str(type_name)
            
            analysis_result["exports"].append(f"{exp.name} ({exp_kind})")

        # 5. データセクションの確認 (初期データ/文字列の手がかり)
        # ExportされたアイテムにMemoryが存在するかどうかで、間接的にデータセクションの存在を推測
        analysis_result["has_data_segments"] = any(type(e.type).__name__.startswith('Memory') for e in module.exports)


        # 6. 言語の推測ロジック (Import関数名による判定)
        imports_text = " ".join(analysis_result["imports"])
        
        if "__wbindgen_" in imports_text or "rust_begin_panic" in imports_text:
            analysis_result["language_guess"] = "Rust (wasm-bindgen)"
        elif "emscripten_" in imports_text or "_sbrk" in imports_text:
            analysis_result["language_guess"] = "C/C++ (Emscripten)"
        elif "syscall/js" in imports_text or "runtime." in imports_text:
            analysis_result["language_guess"] = "Go (TinyGo)"
        else:
            analysis_result["language_guess"] = "Native or Generic WASM (C/C++/Rustの可能性あり)"

        # 成功ステータスに更新
        analysis_result["status"] = "success"

        # Import/Exportが多すぎる場合は一部を省略
        if len(analysis_result["imports"]) > 50:
            analysis_result["imports"] = analysis_result["imports"][:50]
            analysis_result["imports_truncated"] = True
            
        if len(analysis_result["exports"]) > 50:
            analysis_result["exports"] = analysis_result["exports"][:50]
            analysis_result["exports_truncated"] = True

        return analysis_result

    except wasmtime.WasmtimeError as e:
        analysis_result["error"] = f"Wasmtimeによる解析エラー (Wasmファイルが不正な可能性があります): {e}"
        return analysis_result
    except Exception as e:
        # 予期せぬエラーの場合、エラーメッセージを出力
        analysis_result["error"] = f"予期せぬエラー: {e}"
        return analysis_result

# ----------------------------------------------------
# 2. URLからのWasm取得機能
# ----------------------------------------------------

def fetch_wasm_from_url(url):
    """URLからWasmバイナリを取得する関数"""
    try:
        # タイムアウトを設定し、リクエスト
        response = requests.get(url, timeout=15) # タイムアウトを少し長めに設定
        # 200番台以外のステータスコードなら例外を発生
        response.raise_for_status() 
        
        # Content-TypeがWASMでない場合も一応チェック
        content_type = response.headers.get('Content-Type', '')
        if 'wasm' not in content_type and 'octet-stream' not in content_type:
             return {"error": f"Content-TypeがWasmではありません: {content_type}"}
        
        # バイナリデータとして返す
        return response.content
        
    except requests.exceptions.RequestException as e:
        # リクエストエラー (接続失敗、タイムアウト、4xx/5xxエラーなど)
        return {"error": f"URLからのファイル取得中にエラーが発生しました: {e}"}


     


# app.py の mqo_to_obj_and_mtl 関数

def mqo_to_obj_and_mtl(mqo_content, base_name):
    """
    MQOファイルを解析し、OBJとMTL形式の文字列を返します。
    このバージョンでは、座標縮小、NaNチェック、Y軸シフトに加え、
    ダミー法線(vn)を生成してOBJ構文をv/vt/vn形式にします。
    """
    SCALE_FACTOR = 0.005 

    mqo_content = mqo_content.replace('\r\n', '\n')
    
    vertices = []
    tex_coords = []
    faces = []
    materials = {} 
    # 【追加】法線リストを定義 (ここではダミー法線一つのみ)
    normal_coords = [(0.0, 1.0, 0.0)] 
    
    in_vertex_data = False
    in_face_data = False
    
    current_mat_index = 0
    mat_count = 0
    
    # ------------------ 1. MTLファイル作成に必要な材質情報を抽出 ------------------
    # ... (変更なし。省略) ...
    for line in mqo_content.split('\n'):
        line = line.strip()
        
        if line.startswith('Material'):
            try:
                mat_count = int(line.split()[1])
            except:
                continue
        elif line.startswith('"') and current_mat_index < mat_count:
            try:
                mat_name = line.split('"')[1]
                materials[current_mat_index] = mat_name
                current_mat_index += 1
            except:
                pass
            
    if not materials:
        materials[0] = "default_material"
    
    # ------------------ 2. OBJデータ抽出（v, vt, f） ------------------
    
    for line in mqo_content.split('\n'):
        line = line.strip()
        
        if not line or line.startswith('#'): continue
        
        # --- チャンクの開始/終了の検出と状態遷移 ---
        if line.startswith('vertex'):
            in_vertex_data = True
            in_face_data = False 
            continue
        
        elif line.startswith('face'):
            in_vertex_data = False 
            in_face_data = True
            continue
        
        elif line == '}':
            in_vertex_data = False
            in_face_data = False
            continue

        # 頂点データの抽出 (v)
        if in_vertex_data and len(line) > 0 and line[0].isdigit(): 
            try:
                coords = [c for c in line.split() if c]
                
                if len(coords) >= 3:
                    x = float(coords[0])
                    y = float(coords[1])
                    z = float(coords[2])
                    
                    if math.isfinite(x) and math.isfinite(y) and math.isfinite(z): 
                         y_shifted = y + 25.0 
                         # 座標をSCALE_FACTOR (0.005) で自動縮小
                         vertices.append((x * SCALE_FACTOR, y_shifted * SCALE_FACTOR, z * SCALE_FACTOR)) 
                    
            except ValueError:
                continue

        # 面データ、UV座標、マテリアル情報の抽出 (f, vt, usemtl)
        elif in_face_data and len(line) > 0 and line[0].isdigit():
            v_index_start = line.find('V(')
            uv_index_start = line.find('UV(')
            mat_index_start = line.find('M(')
            
            mat_name = materials.get(0, "default_material")
            if mat_index_start != -1:
                mat_index_end = line.find(')', mat_index_start)
                if mat_index_end != -1:
                    try:
                        mat_idx = int(line[mat_index_start + 2:mat_index_end].strip())
                        mat_name = materials.get(mat_idx, mat_name)
                    except:
                        pass
            
            if v_index_start != -1: 
                v_index_end = line.find(')', v_index_start)
                
                uv_indices = []
                if uv_index_start != -1:
                    uv_index_end = line.find(')', uv_index_start)
                    if uv_index_end != -1:
                        uv_str = line[uv_index_start + 3:uv_index_end].strip()
                        if uv_str:
                            uv_raw_values = [c for c in uv_str.split() if c]
                            try:
                                current_face_uv_indices = []
                                for i in range(0, len(uv_raw_values), 2):
                                    u = float(uv_raw_values[i])
                                    v = float(uv_raw_values[i+1])
                                    if math.isfinite(u) and math.isfinite(v):
                                        tex_coords.append((u, v))
                                        current_face_uv_indices.append(len(tex_coords))
                                    else:
                                        continue
                                uv_indices = current_face_uv_indices
                            except ValueError:
                                pass
                
                if v_index_end != -1:
                    v_indices_str = line[v_index_start + 2:v_index_end].strip()
                    
                    if v_indices_str:
                        v_indices = [c for c in v_indices_str.split() if c]
                        try:
                            obj_v_indices = [str(int(i) + 1) for i in v_indices]

                            face_elements = []
                            # 【修正】f行を v/vt/vn 形式で構築
                            for i, v_idx in enumerate(obj_v_indices):
                                vt_idx = uv_indices[i] if uv_indices and i < len(uv_indices) else ''
                                # 【重要】vnインデックスは常に1 (normal_coordsの最初の要素)
                                vn_idx = 1 
                                
                                face_elements.append(f"{v_idx}/{vt_idx}/{vn_idx}")
                                    
                            faces.append({
                                'elements': face_elements,
                                'material': mat_name
                            })
                        except ValueError:
                            continue
    
    # ------------------ 3. OBJ形式の文字列を構築 ------------------
    obj_output = f"# Converted from MQO by Flask App (Scaled by {SCALE_FACTOR} with Dummy Normals)\n"
    obj_output += f"mtllib {base_name}.mtl\n"
    obj_output += f"o {base_name}_mesh\n" 
    
    obj_output += "\n# Vertices\n"
    for v in vertices:
        obj_output += f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n"

    obj_output += "\n# Texture Coordinates\n"
    for uv in tex_coords:
        obj_output += f"vt {uv[0]:.6f} {uv[1]:.6f}\n" 
    
    # 【追加】法線データの出力 (vn)
    obj_output += "\n# Normals\n"
    for vn in normal_coords:
        obj_output += f"vn {vn[0]:.6f} {vn[1]:.6f} {vn[2]:.6f}\n"
        
    obj_output += "\n# Faces (v/vt/vn index)\n"
    current_mat = None
    for face in faces:
        if face['material'] != current_mat:
            obj_output += f"usemtl {face['material']}\n"
            current_mat = face['material']
        obj_output += f"f {' '.join(face['elements'])}\n"
        
    # ------------------ 4. MTL形式の文字列を構築 ------------------
    mtl_output = f"# Material File for {base_name}.obj\n"
    
    for index, name in materials.items():
        mtl_output += f"\nnewmtl {name}\n"
        mtl_output += f"Kd 1.000 1.000 1.000\n" 
        mtl_output += f"Ka 1.000 1.000 1.000\n"

    return obj_output, mtl_output



 

# --- テンプレート (3): 複数URL入力フォーム ---'''"""
HTML_IKKATU_FORM = lambda warning="": f"""
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>一括URLダウンローダー</title>
    {CUSTOM_CSS}
    <style>
        /* URL入力エリアを大きくするスタイル */
        #url_list {{ min-height: 200px; }}
    </style>
</head>
<body>
    <div class="container">
      <h1>📥 一括URLダウンローダー (Ikkatu)</h1>
        <nav>
            <ul>
                <li><a href="/home">🏠ホーム</a></li>
                <li><a href="/h">🐱GITHUBにセーブデータ保存</a></li>
                <li><a href="/cmd">💻Webコマンド実行ツール</a></li>
                <br>
                <li><a href="/run?cmd=">⁉️直接コマンド実行したい方向け...</a></li>
                <li><a href="/link">URL検索✨</a></li>
                <li><a href="/url-dl">🔗オンラインダウンローダー</a></li>
                <li><a href="/ikkatu-url">🔗一括URLダウンローダー🔗</a></li>
                <br>
                <li><a href="/games">ゲーム👿</a></li>
                
            </ul>
        </nav>
      {f'<p class="warning">{warning}</p>' if warning else ''}
        <p>ダウンロードしたいファイルのURLを**改行区切り**で複数入力してください。</p>
        <form method="POST" action="/ikkatu-url">
            <label for="url_list">URLリスト:</label>
            <textarea id="url_list" name="url_list" placeholder="例:
https://example.com/file1.txt
https://example.com/folder/image.png" required></textarea>
            <br>
            <button type="submit">ZIPで一括ダウンロード開始 🚀</button>
        </form>
        <hr>
        <p><a href="/">最初に戻る</a></p>
    </div>
</body>
</html>
"""









# --- CSS定義 ---
CUSTOM_CSS = """
    <style>
        body { font-family: 'Meiryo', sans-serif; margin: 20px; background-color: #f4f4f4; color: #333; }
        .container { max-width: 800px; margin: auto; background: #fff; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h1 { color: #0056b3; text-align: center; }
        input[type="text"], select { width: 98%; padding: 10px; margin-bottom: 10px; border: 1px solid #ddd; border-radius: 4px; font-size: 1rem; box-sizing: border-box; }
        button { background-color: #007bff; color: white; padding: 10px 15px; border: none; border-radius: 4px; cursor: pointer; font-size: 1rem; }
        button:hover { background-color: #0056b3; }
        pre { background-color: #e2e2e2; padding: 15px; border-radius: 4px; overflow-x: auto; white-space: pre-wrap; word-break: break-all; }
        .warning { color: red; font-weight: bold; text-align: center; margin-bottom: 15px; }
    </style>
    <link rel="stylesheet" href="https://kakaomames.github.io/Minecraft-flask-app/static/style.css">
"""

# --- テンプレート (1): URL入力フォーム ---
HTML_FORM_TEMPLATE = lambda warning="": f"""
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>オンラインダウンローダー</title>
    {CUSTOM_CSS}
</head>
<body>
    <div class="container">
     <h1>🔗 オンラインダウンローダー</h1>
        <nav>
            <ul>
                <li><a href="/home">ホーム</a></li>
                <li><a href="/h">GITHUBにセーブデータ保存</a></li>
                <li><a href="/cmd">Webコマンド実行ツール</a></li>
                <br>
                <li><a href="/run?cmd=">直接コマンド実行したい方向け...</a></li>
                <li><a href="/link">URL検索✨</a></li>
                <li><a href="/url-dl">オンラインダウンローダー</a></li>
                <br>
                <li><a href="/ikkatu-url">🔗一括URLダウンローダー🔗</a></li>
                <li><a href="/games">ゲーム👿</a></li>
                
            </ul>
        </nav>
    </header>
        {f'<p class="warning">{warning}</p>' if warning else ''}
        <p>ダウンロードしたいファイルのURLを入力してください。</p>
        <form method="POST" action="/select_name">
            <input type="text" name="url" placeholder="例: https://kakaomames.gothub.io/a/index.html" required>
            <br>
            <button type="submit">ファイル名選択へ進む</button>
        </form>
    </div>
</body>
</html>
"""

# --- テンプレート (2): ファイル名選択フォーム ---
# name1: 'index.html' の形式, name2: '/a/index.html' の形式, original_url: 元のURL
HTML_SELECT_TEMPLATE = lambda name1, name2, original_url: f"""
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ファイル名を選択</title>
    {CUSTOM_CSS}
</head>
<body>
    <div class="container">
     <h1>ファイル名の選択</h1>
        <nav>
            <ul>
                <li><a href="/home">ホーム</a></li>
                <li><a href="/h">GITHUBにセーブデータ保存</a></li>
                <li><a href="/cmd">Webコマンド実行ツール</a></li>
                <br>
                <li><a href="/run?cmd=">直接コマンド実行したい方向け...</a></li>
                <li><a href="/link">URL検索✨</a></li>
                <li><a href="/url-dl">オンラインダウンローダー</a></li>
                <br>
                <li><a href="/ikkatu-url">🔗一括URLダウンローダー🔗</a></li>
                <li><a href="/games">ゲーム👿</a></li>
                
            </ul>
        </nav>
    </header>
        <p>ダウンロードするファイル名を以下の2つの候補から選択してください。</p>
        <form method="POST" action="/download">
            <input type="hidden" name="original_url" value="{original_url}">
            
            <label for="filename_select">ダウンロード名:</label>
            <select id="filename_select" name="filename" required>
                <option value="{name1}">{name1} (ファイル名のみ)</option>
                <option value="{name2}">{name2} (パスを含む)</option>
            </select>
            <br><br>
            <button type="submit">📥 ダウンロード開始</button>
        </form>
        <hr>
        <p>元のURL: <pre>{original_url}</pre></p>
        <p><a href="/">最初に戻る</a></p>
    </div>
</body>
</html>

"""


# --- URLからファイル名候補を抽出するヘルパー関数 (改良版) ---"""'''
def get_filename_options(url):
    """
    例: https://watchdocumentaries.com/wp-content/uploads/games/drift-boss/game.js 
    -> ('game.js', 'drift-boss/game.js') を抽出
    """
    DEFAULT_NAME_BASE = "downloaded_content"
    
    try:
        # URLを解析し、クエリやフラグメントを除去
        parsed_url = urlparse(url)
        path = parsed_url.path.split(';')[0].split('?')[0].strip('/')

        if not path:
            return f"{DEFAULT_NAME_BASE}.bin", f"root_{DEFAULT_NAME_BASE}.bin"
        
        # 1. name1: 最後の要素 (ファイル名のみ)
        # os.path.basenameを使うと安全にファイル名を取得できます
        name1 = os.path.basename(path)
        if not name1: # 例: /path/to/ (スラッシュで終わる場合)
            name1 = f"{DEFAULT_NAME_BASE}.html" # フォルダ名から推測する手もありますが、ここではデフォルト名を返す
        
        # 2. name2: パスの最後の2セグメント
        path_parts = path.split('/')
        # 最後の要素が空（スラッシュ終わり）なら、最後の2つではなく、その前の2つを取得
        if not path_parts[-1] and len(path_parts) > 1:
            name2_parts = path_parts[-3:-1]
        else:
            name2_parts = path_parts[-2:]

        name2 = '/'.join(name2_parts).strip('/')
        if not name2 or name2 == name1: # name1と同じか、うまく取得できなかった場合
            # 最後の3つを取得してみる (e.g. games/drift-boss/game.js)
            name2_parts = path_parts[-3:]
            name2 = '/'.join(name2_parts).strip('/')
            if not name2:
                 name2 = f"full_{name1}" # 最終手段
        
        # / が含まれていると send_file で問題になるため、/ を _ に置き換えて表示 (ダウンロード時にはまた / が入っていると困るので、download関数で処理します)
        display_name2 = name2.replace('/', '_')
        
        # 表示のため、name2もファイル名として妥当な形に調整
        if name1 == name2:
             name2 = f"path_{name1}"

        return name1, name2
        
    except Exception:
        # 何か問題が発生した場合のデフォルト値
        return f"{DEFAULT_NAME_BASE}.bin", f"{DEFAULT_NAME_BASE}_full.bin"


# --- ルート定義...?












# --- HTMLフォームの文字列定義 (トリプルクォート/ヒアドキュメント) ---
def get_link_form_html() -> str:
    """
    /link エンドポイント用のHTMLフォーム文字列を返す
    """
    return """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>URL探索フォームと結果表示</title>
    <style>
        body { font-family: sans-serif; }
        .log-container { background-color: #f4f4f4; border: 1px solid #ddd; padding: 15px; margin-top: 20px; white-space: pre-wrap; font-family: monospace; font-size: 14px; }
        .json-output { background-color: #e6e6ff; border: 1px solid #aaa; padding: 15px; margin-top: 20px; white-space: pre-wrap; font-family: monospace; font-size: 14px; }
        .content-preview { 
            border: 2px solid #333; 
            margin-top: 20px; 
            height: 300px; 
            overflow: auto; 
            padding: 10px; 
            background-color: white; 
        }
    </style>
    <link rel="stylesheet" href="https://kakaomames.github.io/Minecraft-flask-app/static/style.css">
</head>
<body>
    <h1>URL探索✨</h1>
        <nav>
            <ul>
                <li><a href="/home">ホーム</a></li>
                <li><a href="/h">GITHUBにセーブデータ保存</a></li>
                <li><a href="/cmd">Webコマンド実行ツール</a></li>
                <br>
                <li><a href="/run?cmd=">直接コマンド実行したい方向け...</a></li>
                <li><a href="/link">URL検索✨</a></li>
                <li><a href="/url-dl">オンラインダウンローダー</a></li>
                <br>
                <li><a href="/ikkatu-url">🔗一括URLダウンローダー🔗</a></li>
                <li><a href="/games">ゲーム👿</a></li>
                
            </ul>
        </nav>
    <form id="linkForm">
        <input type="text" name="url" id="urlInput" placeholder="URLを入力してください (例: https://example.com)" size="50" required>
        <button type="submit">探索🚀</button>
    </form>

    <div id="loading" style="display:none; color: blue; margin-top: 10px;">処理中... しばらくお待ちください。⏳</div>

    <div id="results" style="margin-top: 30px; display:none;">
        <h2>📝 JSON レスポンス</h2>
        <pre class="json-output" id="jsonOutput"></pre>
        
        <h2>🌐 ネットワークログ (NL / logs)</h2>
        <pre class="log-container" id="networkLog"></pre>

        <h2>📄 コンテンツ (Base64からデコードし表示)</h2>
        <p id="htmlStatus"></p>
        <div class="content-preview" id="contentPreview"></div>
    </div>

    <script>
        document.getElementById('linkForm').addEventListener('submit', async function(e) {
            e.preventDefault(); // デフォルトのフォーム送信をキャンセル

            const url = document.getElementById('urlInput').value;
            const loading = document.getElementById('loading');
            const resultsDiv = document.getElementById('results');
            const jsonOutput = document.getElementById('jsonOutput');
            const networkLog = document.getElementById('networkLog');
            const contentPreview = document.getElementById('contentPreview');
            const htmlStatus = document.getElementById('htmlStatus');

            loading.style.display = 'block';
            resultsDiv.style.display = 'none';

            try {
                // /curl エンドポイントにリクエスト
                const response = await fetch(`/curl?url=${encodeURIComponent(url)}`);
                const json = await response.json();

                // JSON全体を表示
                jsonOutput.textContent = JSON.stringify(json, null, 2);
                
                const data = json.data;

                // ネットワークログを表示
                networkLog.textContent = data.NL || data.logs || 'ログなし';

                // Base64コンテンツをデコード
                // Base64はASCII文字のみなので、デコードは安全に行えます
                const decodedContent = atob(data.code);
                
                // HTMLリライト情報
                const isRewritten = json.data.is_html_rewritten;
                htmlStatus.innerHTML = isRewritten 
                    ? '💡 **HTMLコンテンツ**が検出され、**相対パス**が**絶対URL**に変換されました。'
                    : '（HTMLコンテンツではない、またはリライトされませんでした。）';
                
                // コンテンツをエスケープして表示 (preタグでソースコード表示のように扱う)
                contentPreview.textContent = decodedContent;
                
                // 結果を表示
                resultsDiv.style.display = 'block';

            } catch (error) {
                // ネットワーク接続などのエラーの場合
                jsonOutput.textContent = `リクエストエラー: ${error.message}`;
                networkLog.textContent = `リクエストエラーが発生しました。`;
                resultsDiv.style.display = 'block';
            } finally {
                loading.style.display = 'none';
            }
        });
    </script>
</body>
</html>
"""

# --- 外部コマンド実行とログ取得 (バイナリ対応) ---
def run_curl(url: str) -> Dict[str, Union[bytes, str]]:
    """
    curl -v -L URL を実行し、コンテンツ(bytes)とログ(str)を返す
    """
    try:
        # text=False で stdout/stderr をバイト列(バイナリ)として受け取る
        result = subprocess.run(
            ['curl', '-v', '-L', url],
            capture_output=True,
            timeout=30 # タイムアウト設定
        )
        
        # ログ (-v の出力) は stderr に含まれるので、UTF-8でデコード
        logs = result.stderr.decode('utf-8', errors='ignore')
        
        return {
            'content': result.stdout,
            'log': logs,
            'status': 'success'
        }
    except subprocess.TimeoutExpired:
        return {'content': b'', 'log': 'Error: Curl command timed out.', 'status': 'timeout'}
    except Exception as e:
        return {'content': b'', 'log': f'Error: {str(e)}', 'status': 'error'}

# --- HTMLパス変換 (案1ロジック採用) ---
def rewrite_html_paths(html_content_bytes: bytes, base_url: str) -> Tuple[bytes, bool]:
    """
    BeautifulSoupでHTMLを解析し、相対パスを絶対パスに変換する
    """
    # 1. バイト列を文字列にデコード
    try:
        html_content_str = html_content_bytes.decode('utf-8')
    except UnicodeDecodeError:
        # デコードできない場合はHTMLではないと判断
        return html_content_bytes, False

    # 2. Beautiful Soupで解析と<html>タグの存在チェック
    try:
        soup = BeautifulSoup(html_content_str, 'html.parser')
        
        # <html>タグが見つからなければ、HTMLコンテンツではないと判断 (案1ロジック)
        if not soup.html:
            return html_content_bytes, False

        # 3. HTMLタグと属性の書き換え処理
        tags_and_attrs = {
            'a': 'href', 'link': 'href', 'script': 'src', 
            'img': 'src', 'source': 'src', 'video': 'poster',
        }

        for tag, attr in tags_and_attrs.items():
            for element in soup.find_all(tag):
                if element.has_attr(attr):
                    url = element[attr]
                    # 絶対URL以外を対象とする
                    if not urlparse(url).scheme: 
                        absolute_url = urljoin(base_url, url)
                        element[attr] = absolute_url
        
        # 4. 書き換えたHTMLをバイト列に戻す
        rewritten_html_bytes = str(soup).encode('utf-8')
        return rewritten_html_bytes, True

    except Exception as e:
        print(f"HTML parsing/rewriting error: {e}")
        # エラーが発生した場合は、元のバイト列を返す
        return html_content_bytes, False

# --- エンドポイント1: URL入力フォーム ---
@app.route('/link', methods=['GET', 'POST'])
# print("link")
def link_form() -> Response:
    """
    URL入力フォームの表示と、POSTリクエストを/curlへリダイレクトする処理
    """
    if request.method == 'POST':
        url = request.form.get('url')
        if url:
            # POSTを受け取り、GETで処理する /curl へリダイレクト
            return redirect(url_for('curl_request', url=url))
        
    # GETリクエスト、またはPOSTでURLがない場合は、直接HTML文字列を返す
    return Response(get_link_form_html(), mimetype='text/html')

# --- エンドポイント2: curl実行と結果表示 (JSONレスポンス) ---
@app.route('/curl', methods=['GET', 'POST'])
# print("curl")
def curl_request() -> Tuple[Response, int]:
    """
    curl -v -L を実行し、結果をJSON形式で返す
    """
    url = request.args.get('url') # GETパラメータからURLを取得
    
    if not url:
        return jsonify({
            'data': {
                'url': '',
                'code': '',
                'logs': 'Error: URL parameter is missing.',
                'NL': 'Error: URL parameter is missing.',
            }
        }), 400

    # 1. curlコマンドを実行
    result = run_curl(url)
    
    # 2. コンテンツがHTMLであればパスを変換 (Base64エンコード前にリライト)
    content_binary = result['content']
    
    # HTML判定とパスリライトの実行
    content_binary, is_html = rewrite_html_paths(content_binary, url)
    
    # 3. バイナリコンテンツをBase64にエンコード
    # Base64はバックスラッシュをそのまま使用するため、JSONの要件にも合致します
    content_base64 = base64.b64encode(content_binary).decode('utf-8')
    
    # 4. JSONレスポンスの構築
    response_data = {
        'url': url,
        # code: curlの結果のバイナリ(Base64エンコード)
        'code': content_base64, 
        # logs: curlコマンドの -v で出たやつ
        'logs': result['log'],
        # NL: Network Logの略。logsと同じ内容を格納
        'NL': result['log'],
        # (追加) HTMLをリライトしたかどうかの情報
        'is_html_rewritten': is_html 
    }

    # 成功ステータスでJSONを返す
    return jsonify({'data': response_data}), 200






# --- ZIP構造のためのヘルパー関数 ---
from urllib.parse import urlparse

def get_filepath_in_zip(url: str) -> str:
    """
    URLからクエリ、フラグメントを除去し、ホスト名以下のパスをZIP内のファイルパスとして返す。
    例: https://example.com/assets/js/main.js?v=1 -> assets/js/main.js
    """
    try:
        parsed_url = urlparse(url)
        # スキームとネットロケーション（ホスト名）を除いたパス部分を取得
        path_in_zip = parsed_url.path.split(';')[0].split('?')[0].strip('/')
        
        # パスが空の場合、ホスト名に基づいてデフォルト名を生成
        if not path_in_zip:
            # ドメイン名 + .html など
            host_parts = parsed_url.netloc.split('.')
            base_name = host_parts[-2] if len(host_parts) >= 2 else "index"
            path_in_zip = f"{base_name}_index.html"
            
        return path_in_zip
        
    except Exception:
        # 解析エラーの場合のフォールバック
        return "download_error_unparsable.bin"



        


# --- ルート定義 --- (一番下にしたっかったけど、失敗しました。)
"""
njnimimijjnkkibgchvbbubuivghbuhbihhbhbhibhuvhububhubgybgybuhbuhbhubgy uhbijbihbygbuhbhubbj hb gu bh njbjb bh
今から入れる保険ありますか⁉️
kakaomamesと、pokemogukunnsと、pokemogukunnと、kakaomameと、pokemogukunnsann、いっぱい活動名あるな…
"""
















# FSK (Flask Secret Key) を環境変数から取得
app.secret_key = os.environ.get('FSK', 'my_insecure_development_key')


# ルートURL ("/")'''
@app.route('/h', methods=['GET'])
# print("/h")
def indexhhh():
    return render_template('github1.html')

# GitHub APIへのデータ送信エンドポイント - 上書き保存機能付き
@app.route('/post', methods=['POST'])
def handle_github_post():
    # 略語環境変数の取得
    GITHUB_TOKEN = os.environ.get("GAP")  # GitHub APIpad
    REPO_OWNER = os.environ.get("GN")     # GitHub Name (Owner)

    # 環境変数チェック (FSKはFlaskが内部で使うため省略)
    if not (GITHUB_TOKEN and REPO_OWNER):
        return jsonify({"error": "必須環境変数が設定されていません。(GAP, GN)"}), 500

    # 1. データの取得と構造チェック
    try:
        data = request.get_json() if request.is_json else json.loads(request.form.get('data'))
        
        metadata = data.get('metadata')
        data_content = metadata.get('data')
        
        file_type = metadata.get('type')
        filename = metadata.get('name')
        content_raw = data_content.get('code')
        file_url = data_content.get('url') 
        
        if not all([file_type, filename, content_raw, file_url]):
             return jsonify({"error": "JSON構造に不足があります。'type', 'name', 'code', 'url'は必須です。"}), 400
             
    except Exception:
        return jsonify({"error": "無効なJSON形式またはJSON構造が不正です。"}), 400


    # 2. リポジトリ名とファイルパスの動的抽出
    try:
        # URLからリポジトリ名と相対パス部分を抽出
        # 例: https://github.com/GN/project_repo/path/to/file/
        url_base_part = file_url.split(f"github.com/{REPO_OWNER}/", 1)[1]
        
        # repo_name/path... から repo_name の部分を取得
        REPO_NAME = url_base_part.split('/', 1)[0]
        
        # path... の部分を取得し、不要なスラッシュを除去
        path_suffix = url_base_part.split('/', 1)[1].strip('/')

        if not REPO_NAME:
            return jsonify({"error": "URLからリポジトリ名を抽出できませんでした。URL形式を確認してください。"}), 400

        # 最終的なリポジトリ内のファイルパス (例: path/to/filename.py)
        file_path_in_repo = f"{path_suffix}/{filename}" if path_suffix else filename

    except Exception:
        return jsonify({"error": "ファイルパス(URL)の解析に失敗しました。URL形式が '...github.com/{GN}/{リポジトリ名}/...' 形式か確認してください。"}), 500

    # 3. コンテンツのBase64エンコード
    TEXT_TYPES = ['html', 'css', 'py', 'js', 'json', 'cpp', 'yaml', 'md']
    try:
        if file_type.lower() in TEXT_TYPES:
            content_encoded = base64.b64encode(content_raw.encode('utf-8')).decode('utf-8')
        else:
            content_encoded = content_raw # バイナリは既エンコード済みと見なす
    except Exception as e:
        return jsonify({"error": f"コンテンツのエンコードに失敗しました: {str(e)}"}), 500

    # 4. ファイルのSHAを取得（上書きのために必要）
    current_sha = None
    github_api_url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/contents/{file_path_in_repo}"
    
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json",
    }
    
    action_type = "Create"
    try:
        get_response = requests.get(github_api_url, headers=headers)
        
        if get_response.status_code == 200:
            # 既存ファイルが存在する -> SHAを取得し、更新モードへ
            current_sha = get_response.json().get('sha')
            action_type = "Update"
        elif get_response.status_code == 404:
            # ファイルが存在しない -> 新規作成モード
            pass
        else:
            get_response.raise_for_status()

    except requests.exceptions.RequestException:
        # GETリクエストの通信エラーは無視し、PUTで再試行させる（通常は404か200が来る）
        pass


    # 5. GitHub APIへのPUTリクエスト（作成または更新）
    
    payload = {
        "message": f"feat: {action_type} file {filename} via Flask Vercel tool. [Auto Commit]",
        "content": content_encoded,
    }
    
    # 更新の場合のみSHAを追加
    if current_sha:
        payload["sha"] = current_sha
    
    try:
        put_response = requests.put(github_api_url, headers=headers, json=payload)
        put_response.raise_for_status()

        # 成功レスポンスを返す
        return jsonify({
            "status": "success",
            "message": f"GitHubファイル '{file_path_in_repo}' の{action_type}に成功しました！🎉",
            "action_type": action_type,
            "commit_url": put_response.json().get('commit', {}).get('html_url'),
            "file_url": put_response.json().get('content', {}).get('html_url')
        }), 200

    except requests.exceptions.RequestException as e:
        error_details = put_response.json() if 'put_response' in locals() and put_response.text else "APIからの詳細な応答なし"
        
        return jsonify({
            "status": "error",
            "message": "GitHub APIでのファイル操作に失敗しました。",
            "details": str(e),
            "github_response_detail": error_details
        }), put_response.status_code if 'put_response' in locals() else 500








#### HTML長くね❓



import os
import random
import requests
from flask import Flask, request, render_template_string



# レスポンスを表示するためのシンプルなHTMLテンプレート
XEROXAPP_TEMPLATE = """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HTML取得結果</title>
    <style>
        body { font-family: 'Arial', sans-serif; margin: 20px; background-color: #f4f7f6; color: #333; }
        h1 { color: #007bff; }
        .container { background-color: #fff; padding: 20px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1); max-width: 900px; margin: auto; }
        pre { 
            background-color: #282c34; 
            color: #f8f8f8; 
            padding: 15px; 
            border-radius: 4px; 
            overflow-x: auto; 
            white-space: pre-wrap; 
            word-break: break-all;
            max-height: 400px;
        }
        .error { color: #dc3545; font-weight: bold; background-color: #ffe0e0; padding: 10px; border-radius: 4px; }
        .info { margin-bottom: 20px; border-left: 4px solid #ffc107; padding-left: 10px; background-color: #fffbe6; padding: 10px; border-radius: 4px; }
        .usage { margin-top: 30px; padding: 10px; border: 1px dashed #ccc; border-radius: 4px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>外部HTML取得結果 (Flaskサーバー実行) 🚀</h1>
        <div class="info">
            <strong>使用方法:</strong> ブラウザで <code>/fetch?number=X</code> にアクセスしてください。<br>
            X = 1: 1桁 (0-9), X = 2: 2桁 (00-99), X = 3: 3桁 (000-999), X = 4: 4桁 (0000-9999)
        </div>
        
        <p><strong>リクエスト詳細:</strong></p>
        <ul>
            <li><strong>要求された桁数パート (number):</strong> {{ number_part }}</li>
            <li><strong>生成されたランダム番号:</strong> {{ random_part }}</li>
            <li><strong>フェッチ先の完全なURL:</strong> <code>{{ full_url }}</code></li>
            <li><strong>ステータスコード:</strong> <span style="color: {{ '#dc3545' if status_code != 200 else '#198754' }}; font-weight: bold;">{{ status_code }}</span></li>
        </ul>

        <h2>取得したHTMLコンテンツ:</h2>
        {% if error_message %}
            <pre class="error">エラー: {{ error_message }}</pre>
        {% else %}
            <pre>{{ html_content }}</pre>
        {% endif %}

        <div class="usage">
            <p><strong>実行環境:</strong> このフェッチはサーバーサイド (Python) で実行されています。これにより、外部サイトのHTMLを問題なく取得できます。</p>
        </div>
    </div>
</body>
</html>
"""

def generate_url_and_fetch(number_param):
    """
    numberパラメータに基づいてランダムな数字を生成し、URLを構築してフェッチを実行します。
    """
    
    # 桁数とゼロパディングのフォーマットを決定
    max_val = None
    padding = None
    
    # number_paramの型を文字列として扱う
    if number_param == '1':
        max_val = 9
        padding = 1
    elif number_param == '2':
        max_val = 99
        padding = 2
    elif number_param == '3':
        max_val = 999
        padding = 3
    elif number_param == '4':
        max_val = 9999
        padding = 4
    else:
        # 無効なパラメータの場合
        return {
            "status_code": 400,
            "error_message": f"無効な 'number' パラメータです。'{number_param}' ではなく、1, 2, 3, 4のいずれかを指定してください。",
            "number_part": number_param,
            "random_part": "N/A",
            "full_url": "N/A",
            "html_content": ""
        }

    # ランダムな数字を生成し、ゼロパディング"'''
    random_num = random.randint(0, max_val)
    random_part = str(random_num).zfill(padding) 
    
    # ターゲットURLを構築
    full_url = f"https://xeroxapp{random_part}.vercel.app"
    
    # コンソールに情報を表示
    print(f"--- Pythonフェッチログ ---")
    print(f"要求桁数: {padding} (number={number_param})")
    print(f"生成された番号: {random_part}")
    print(f"フェッチ先URL: {full_url}")

    # HTMLコンテンツの取得
    try:
        # requestsで外部URLにアクセス
        # ユーザーエージェントを設定し、タイムアウトを設定
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        response = requests.get(full_url, timeout=15, headers=headers)
        
        status_code = response.status_code
        
        # 成功の場合
        if status_code == 200:
            html_content = response.text.strip()
            print(f"ステータスコード: {status_code} (成功)")
            return {
                "status_code": status_code,
                "error_message": None,
                "number_part": number_param,
                "random_part": random_part,
                "full_url": full_url,
                "html_content": html_content
            }
        # 成功以外の場合
        else:
            error_message = f"外部サーバーエラー: HTTPステータスコード {status_code} - ページの取得に失敗しました。"
            print(f"ステータスコード: {status_code} (エラー)")
            return {
                "status_code": status_code,
                "error_message": error_message,
                "number_part": number_param,
                "random_part": random_part,
                "full_url": full_url,
                "html_content": ""
            }

    except requests.exceptions.RequestException as e:
        # タイムアウトや接続エラーなど
        error_message = f"リクエスト中にエラーが発生しました: {e}"
        print(f"エラー: {error_message}")
        return {
            "status_code": 500,
            "error_message": error_message,
            "number_part": number_param,
            "random_part": random_part,
            "full_url": full_url,
            "html_content": ""
        }
    finally:
        print(f"--- 処理完了 ---")

@app.route('/xerxapp', methods=['GET'])
def fetch_external_html():
    """
    URLのクエリパラメータ 'number' に基づいて外部HTMLをフェッチし、結果をレンダリングします。
    """
    # URLから 'number' パラメータを取得 (デフォルトは '1')
    number_param = request.args.get('number', '1') 
    
    # フェッチロジックを実行
    result = generate_url_and_fetch(number_param)

    # テンプレートをレンダリングして返す
    return render_template_string(
        XEROXAPP_TEMPLATE,
        number_part=result['number_part'],
        random_part=result['random_part'],
        full_url=result['full_url'],
        status_code=result['status_code'],
        error_message=result['error_message'],
        html_content=result['html_content']
    )















# 新規エンドポイント: フォーム表示
@app.route('/ikkatu-url', methods=['GET'])
def ikkatu_url_form():
    """
    複数URL入力フォームを表示
    """
    return render_template_string(HTML_IKKATU_FORM())

# 新規エンドポイント: 一括ダウンロード実行 (CURL対応版)
@app.route('/ikkatu-url', methods=['POST'])
def ikkatu_url_download():
    """
    フォームから受け取ったURLリストのファイルをダウンロードし、ZIPにまとめて返す。
    ダウンロードには 'curl -v -L' を使用し、ログを収集する。
    """
    url_list_raw = request.form.get('url_list')
    
    if not url_list_raw:
        return render_template_string(HTML_IKKATU_FORM("URLを入力してください。")), 400
    
    urls = [url.strip() for url in url_list_raw.split('\n') if url.strip()]
    
    if not urls:
        return render_template_string(HTML_IKKATU_FORM("有効なURLが一つもありませんでした。")), 400

    # ZIPファイル作成用のバッファ
    buffer = io.BytesIO()
    
    # ダウンロードログを格納する文字列
    log_content = io.StringIO()
    log_content.write("--- 一括URLダウンロード 実行ログ ---\n")
    
    # ログファイルをZIPのルートに入れるため、ファイル名を固定
    LOG_FILENAME = "download_execution_log.txt"
    
    try:
        # ZIPファイルをオープンし、処理を開始
        # ZIPファイル全体はディスクではなく、メモリバッファ(buffer)に作成されます
        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for i, target_url in enumerate(urls):
                log_content.write(f"\n[{i+1}/{len(urls)}] 🚀 URL: {target_url}\n")
                
                # ZIP内のパスを決定 (構造化)
                zip_file_path = get_filepath_in_zip(target_url) 

                try:
                    # 1. 'curl -v -L URL' コマンドを実行
                    result = subprocess.run(
                        ['curl', '-v', '-L', target_url],
                        capture_output=True,
                        timeout=30 
                    )

                    # ログ (-v の出力) を収集
                    logs = result.stderr.decode('utf-8', errors='ignore')
                    log_content.write(logs)
                    
                    if result.returncode == 0 and result.stdout:
                        content_binary = result.stdout
                        
                        # 2. ZIPに書き込む
                        zipf.writestr(zip_file_path, content_binary)
                        log_content.write(f"✅ 成功: ファイルをZIPパス '{zip_file_path}' ({len(content_binary)} bytes) に追加しました。\n")
                        
                    else:
                        # エラーログをZIPに追加
                        error_msg = f"❌ CURL実行エラー。終了コード: {result.returncode}。"
                        log_content.write(error_msg + "\n")
                        # エラーファイルは "error_logs/" ディレクトリに格納
                        zip_error_log_path = f"error_logs/{i+1:02d}_error.log" 
                        # エラーメッセージとcurlログをエラーファイルとしてZIPに追加
                        zipf.writestr(zip_error_log_path, (error_msg + "\n" + logs).encode('utf-8'))
                        log_content.write(f"⚠️ エラーログをZIPパス '{zip_error_log_path}' に保存しました。\n")

                except subprocess.TimeoutExpired:
                    error_msg = f"❌ タイムアウトエラー: {target_url} のダウンロードが30秒を超えました。"
                    log_content.write(error_msg + "\n")
                    zip_error_log_path = f"error_logs/{i+1:02d}_timeout.log"
                    zipf.writestr(zip_error_log_path, error_msg.encode('utf-8'))

                except Exception as e:
                    error_msg = f"❌ 予期せぬエラー: {str(e)}"
                    log_content.write(error_msg + "\n")
                    zip_error_log_path = f"error_logs/{i+1:02d}_fatal.log"
                    zipf.writestr(zip_error_log_path, error_msg.encode('utf-8'))
        
            # 🚀 ZIPクローズエラー解消の修正ポイント
            # 実行ログ全体をZIPのルートに追加 (LOG_FILENAME)
            # withブロックの内側なので、zipfはまだ開いています。
            zipf.writestr(LOG_FILENAME, log_content.getvalue().encode('utf-8'))
            log_content.write(f"\n--- 実行ログをルート階層の '{LOG_FILENAME}' としてZIPに追加しました。---\n")

        # 4. バッファのポインタを先頭に戻す
        buffer.seek(0)
        
        # 5. ZIPファイルをクライアントに送信
        return send_file(
            buffer, 
            mimetype='application/zip',
            as_attachment=True,
            download_name='bulk_download_structured_with_log.zip'
        )

    except Exception as e:
        # この try-except は主に ZIP作成失敗などの致命的なエラーをキャッチします
        error_message = f"致命的なZIP作成エラーが発生しました: {str(e)}"
        print(f"🚨 致命的なエラー: {error_message}")
        return render_template_string(HTML_IKKATU_FORM(f"致命的なエラーが発生しました: {str(e)}")), 500


        






        


@app.route('/url-dl', methods=['GET'])
def indexl():
    """最初のURL入力フォームを表示"""
    return render_template_string(HTML_FORM_TEMPLATE())

@app.route('/select_name', methods=['POST'])
def select_name():
    """URLを受け取り、ファイル名選択フォームを表示"""
    url = request.form.get('url')
    
    if not url:
        return render_template_string(HTML_FORM_TEMPLATE("URLを入力してください。")), 400
        
    # URLからファイル名候補を抽出
    name1, name2 = get_filename_options(url)
    
    # ファイル名選択フォームをレンダリング
    return render_template_string(HTML_SELECT_TEMPLATE(name1, name2, url))

@app.route('/download', methods=['POST'])
def download():
    """選択されたファイル名とURLでダウンロード処理を実行"""
    target_url = request.form.get('original_url')
    download_name = request.form.get('filename')

    if not target_url or not download_name:
        return render_template_string(HTML_FORM_TEMPLATE("URLまたはファイル名が不正です。")), 400

    # 2. curlコマンドを構築し実行
    # -sL: サイレントモードでリダイレクトを追跡
    # ユーザーの要望通り、curl -L を使用してファイル内容を取得します。
    try:
        result = subprocess.run(
            ['curl', '-s', '-L', '-#', '-C', '-', target_url],
            capture_output=True,
            check=True,
            timeout=80 # タイムアウトを少し長めに設定
        )

        file_data = io.BytesIO(result.stdout)
        
        # ファイルとしてクライアントに送信
        # download_nameとしてユーザーが選択したファイル名を設定
        return send_file(
            file_data,
            mimetype='application/octet-stream', # 一般的なバイナリファイル
            as_attachment=True,
            download_name=download_name.replace('/', '_') # ファイル名に / が含まれると問題があるので _ に置換
        )

    except subprocess.CalledProcessError as e:
        error_output = e.stderr.decode('utf-8', errors='ignore')
        error_message = f"ダウンロード中にエラーが発生しました。Exit Code: {e.returncode} / Error Output: {error_output}"
        return render_template_string(f'<div class="container"><h1 class="warning">ダウンロードエラー</h1><pre>{error_message}</pre><p><a href="/">戻る</a></p></div>'), 500

    except Exception as e:
        return render_template_string(f'<div class="container"><h1 class="warning">予期せぬエラー</h1><pre>{str(e)}</pre><p><a href="/">戻る</a></p></div>'), 500

# HTMLテンプレートをPythonコード内に直接記述'''
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Webコマンド実行ツール (Flask)</title>
    <style>
        body { font-family: 'Meiryo', sans-serif; margin: 20px; background-color: #f4f4f4; color: #333; }
        .container { max-width: 800px; margin: auto; background: #fff; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h1 { color: #0056b3; text-align: center; }
        textarea { width: 98%; padding: 10px; margin-bottom: 10px; border: 1px solid #ddd; border-radius: 4px; font-size: 1rem; box-sizing: border-box; }
        button { background-color: #007bff; color: white; padding: 10px 15px; border: none; border-radius: 4px; cursor: pointer; font-size: 1rem; }
        button:hover { background-color: #0056b3; }
        pre { background-color: #e2e2e2; padding: 15px; border-radius: 4px; overflow-x: auto; white-space: pre-wrap; word-break: break-all; }
        .warning { color: red; font-weight: bold; text-align: center; margin-bottom: 15px; }
    </style>
    <link rel="stylesheet" href="https://kakaomames.github.io/Minecraft-flask-app/static/style.css">
</head>
<body>
    <div class="container">
        <h1>Webコマンド実行ツール (Flask)</h1>
        
        <nav>
            <ul>
                <li><a href="/home">ホーム</a></li>
                <li><a href="/h">GITHUBにセーブデータ保存</a></li>
                <li><a href="/cmd">Webコマンド実行ツール</a></li>
                <br>
                <li><a href="/run?cmd=">直接コマンド実行したい方向け...</a></li>
                <li><a href="/link">URL検索✨</a></li>
                <li><a href="/url-dl">オンラインダウンローダー</a></li>
                <br>
                <li><a href="/ikkatu-url">🔗一括URLダウンローダー🔗</a></li>
                <li><a href="/games">ゲーム👿</a></li>
                
            </ul>
        </nav>
        <p class="warning">警告: このツールは非常に危険です。自己責任で、信頼できる環境でのみ使用してください。</p>

        <form method="POST">
            <label for="command">実行したいコマンドを入力してください:</label><br>
            <textarea id="command" name="command" rows="10" placeholder="例: ls -l (Linux/macOS), dir (Windows)"></textarea><br>
            <button type="submit">コマンドを実行</button>
        </form>

        {% if output %}
            <hr>
            <h2>コマンド実行結果:</h2>
            <pre>{{ output }}</pre>
        {% endif %}
    </div>
</body>
</html>
"""


def run():
    long = request.args.get("lang")
    if not long:
        return "<h1>404 Not Found</h1>", 200

    


@app.route("/run")
def run_command():
    cmd = request.args.get("cmd")
    if not cmd:
        return "Error: No command provided.", 400

    print(f"[実行] {cmd}")
    try:
        output = subprocess.getoutput(cmd)
        return f"<pre>{output}</pre>"
    except Exception as e:
        return f"<pre>実行エラー: {str(e)}</pre>", 500

    
@app.route('/favicon.ico')
def favicon():
    return send_from_directory('static', 'favicon.ico', mimetype='image/vnd.microsoft.icon')

@app.route('/favicon.png')
def favicons():
    return send_from_directory('static', 'favicon.ico', mimetype='image/vnd.microsoft.icon')

@app.route('/favicon.svg')
def faviconing():
    return send_from_directory('static', 'favicon.ico', mimetype='image/vnd.microsoft.icon')



"""
色見にくくね?
"""

@app.route('/', methods=['GET'])
def indexhhhhhhhh():
    """最初のURL入力フォームを表示"""
    return render_template('index.html')


@app.route('/home', methods=['GET'])
def indexhhhhhhhd():
    """最初のURL入力フォームを表示"""
    return render_template('home.html')

@app.route('/games', methods=['GET'])
def indexhhhhhhd():
    """最初のURL入力フォームを表示"""
    return render_template('game.html')




    








@app.route('/cmd', methods=['GET', 'POST'])
def indexs():
    output = ""
    if request.method == 'POST':
        command = request.form['command'].strip()
        if not command:
            output = "警告: コマンドを入力してください。"
        else:
            try:
                # subprocess.run を使用してコマンドを実行
                # shell=True はセキュリティリスクが高いため注意
                # text=True は Python 3.7以降で推奨
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    check=True,
                    encoding='utf-8' # 日本語の文字化け対策
                )
                output = f"--- コマンド実行結果 ---\n{result.stdout}"
                if result.stderr:
                    output += f"\n--- エラー出力 ---\n{result.stderr}"
                output += "\n--- 実行完了 ---"

            except subprocess.CalledProcessError as e:
                output = (
                    f"--- エラー発生 (終了コード: {e.returncode}) ---\n"
                    f"コマンド: {e.cmd}\n"
                    f"標準出力:\n{e.stdout}\n"
                    f"標準エラー出力:\n{e.stderr}\n"
                    f"--- 実行失敗 ---"
                )
            except Exception as e:
                output = f"--- 予期せぬエラー ---\n{str(e)}\n--- 実行失敗 ---"
    
    return render_template_string(HTML_TEMPLATE, output=output)



    
import json
import requests
import urllib.parse
from flask import Flask, jsonify, request, render_template_string, send_file
import io # ダウンロードのためにバイトデータを扱う

# ----------------------------------------------------------------------
# 1. セットアップと定数の定義
# ----------------------------------------------------------------------



# 外部APIのベースURL'''
TURBOWARP_API_BASE = "https://trampoline.turbowarp.org/api/projects/"
# プロジェクト本体を取得するためのCURLコマンドのベースURL (ユーザー指定)
BASE_URL = "https://xeroxapp032.vercel.app/dl?data_url="
print(f"BASE_URL:{BASE_URL}")

# ----------------------------------------------------------------------
# 2. HTMLテンプレートの定義 (index.html, license.html)
# ----------------------------------------------------------------------

# index.html
INDEXSS_HTML = r"""
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>Scratchプロジェクトデータ取得</title>
    <style>
        body { font-family: sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
        h1 { color: #333; }
        input[type="text"] { width: 80%; padding: 10px; margin-right: 10px; }
        button { padding: 10px 20px; cursor: pointer; }
        pre { background-color: #f4f4f4; padding: 15px; border-radius: 5px; white-space: pre-wrap; word-break: break-all; }
        .result-section { margin-top: 20px; border-top: 2px solid #ccc; padding-top: 15px; }
        .download-link, .license-link { margin-top: 15px; display: block; }
    </style>
</head>
<body>
    <h1>Scratchプロジェクトデータ解析</h1>
    <p>プロジェクトのURLを入力してください（トークン付きも可）。</p>
    
    <input type="text" id="projectUrl" placeholder="例: https://projects.scratch.mit.edu/123456789?token=..." value="https://scratch.mit.edu/projects/846673644">
    <button onclick="getData()">データ取得</button>
    
    <a href="/license" target="_blank" class="license-link">ライセンス（免責事項）を確認する</a>

    <div id="result" class="result-section" style="display:none;">
        <h2>📝 解析結果</h2>
        <pre id="jsonOutput"></pre>
        
        <p>
            ⚠️ **ダウンロードステップ:** トークンが切れる前に、以下のボタンをクリックしてプロジェクトデータを取得してください。
        </p>
        <button id="downloadButton" onclick="downloadFile()" style="padding: 15px; background-color: #4CAF50; color: white; border: none; border-radius: 5px;">
            💾 プロジェクトファイル (.sb3) をダウンロード
        </button>
    </div>

    <script>
        // ボタンクリックでAPIを呼び出す関数
        function getData() {
            const fullUrl = document.getElementById('projectUrl').value;
            // URLからプロジェクトIDを抽出 (正規表現でID部分のみを取得)
            //例:https://scratch.mit.edu/projects/1059423894
            const match = fullUrl.match(/scratch\.mit\.edu\/projects\/(\d+)/);
            if (!match) {
                alert("有効なScratchプロジェクトURLを入力してください。");
                return;
            }
            const projectId = match[1];
            
            // Flask APIへGETリクエスト
            fetch(`/projects/${projectId}`)
                .then(response => response.json())
                .then(data => {
                    // 取得したJSONデータを整形して表示
                    document.getElementById('jsonOutput').textContent = 
                        JSON.stringify(data, null, 2);
                    document.getElementById('result').style.display = 'block';
                    
                    // ダウンロードボタンに data_url を保持させる
                    const downloadButton = document.getElementById('downloadButton');
                    downloadButton.setAttribute('data-url', data.data_url);
                    
                    alert('データ取得完了！トークンを確認し、ダウンロードに進んでください。');
                })
                .catch(error => {
                    console.error('API Error:', error);
                    document.getElementById('jsonOutput').textContent = 
                        'データの取得に失敗しました。プロジェクトIDを確認してください。';
                    document.getElementById('result').style.display = 'block';
                });
        }
        
        // ダウンロード処理関数
        function downloadFile() {
            const downloadButton = document.getElementById('downloadButton');
            const dataUrl = downloadButton.getAttribute('data-url');
            
            if (!dataUrl || dataUrl.includes("トークンが見つからなかった")) {
                alert("トークンがないため、ダウンロードできません。トークン付きのURLで再試行してください。");
                return;
            }
            
            // data_urlをクエリパラメータとして /dl に渡し、ダウンロードを開始させる
            window.location.href = `/dl?data_url=${encodeURIComponent(dataUrl)}`;
        }
    </script>
</body>
</html>
"""

# license.html'''
LICENSE_HTML = """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>ライセンスと免責事項</title>
    <style>
        body { font-family: sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
        h1 { color: #CC0000; }
        p { line-height: 1.6; }
    </style>
</head>
<body>
    <h1>⚠️ ライセンスと免責事項 ⚠️</h1>
    <p>
        **このサイトを使って得たデータ（Scratchプロジェクトファイルなど）において、我々は一切の責任を負いません。**
    </p>
    <p>
        プロジェクトファイルの利用は、元のプロジェクト作者の意図およびScratchの利用規約（著作権、コミュニティガイドライン）に従ってください。
    </p>
    <p>
        本サービスは、あくまで解析とデータ取得の補助を目的としています。ファイルの内容、著作権、および利用によって生じるいかなる問題についても、利用者の責任となります。
    </p>
    <a href="/scratch">ホームに戻る</a>
</body>
</html>
"""


# ----------------------------------------------------------------------
# 3. ルートの定義
# ----------------------------------------------------------------------
# 3-1. home /scratch (scratch.html)
@app.route('/scratch')
def scratch():
    """scratchページを表示する。"""
    return render_template_string(INDEXSS_HTML)
print(f"Flask Route: /indexss を定義しました。")


# 3-2. ライセンス /license (license.html)
@app.route('/license')
def license_page():
    """免責事項ページを表示する。"""
    return render_template_string(LICENSE_HTML)
print(f"Flask Route: /license を定義しました。")


# 3-3. プロジェクト情報取得 API /projects/<id> (前回と同一ロジック)
@app.route('/projects/<int:project_id>', methods=['GET', 'POST'])
def get_project_data(project_id):
    """TurboWarp APIからプロジェクト情報を取得し、整形して返す。"""
    
    # ... [前回の get_project_data のロジックとほぼ同じ] ...
    
    api_url = f"{TURBOWARP_API_BASE}{project_id}"
    print(f"APIリクエストURL:{api_url}")

    # Curlコマンドのログ出力 (ご要望のログとしてprint)
    curl_command = f"curl -v -L {api_url}"
    print(f"Curl実行シミュレーション: {curl_command}")

    try:
        response = requests.get(api_url)
        response.raise_for_status() 
        raw_data = response.json()
        print(f"raw_dataを正常に取得しました。ID:{raw_data.get('id')}")

    except requests.exceptions.RequestException as e:
        error_message = f"APIからのデータ取得中にエラーが発生しました: {e}"
        print(f"エラー:{error_message}")
        return jsonify({"error": error_message}), 500

    project_token = raw_data.get("project_token", "N/A")
    print(f"project_token:{project_token}")
    
    # データの整形とdata_urlの生成 (省略せずすべて含めます)
    sorted_data = {
        "id": raw_data.get("id"),
        "title": raw_data.get("title"),
        "project_token": project_token,
        "description": raw_data.get("description"),
        "instructions": raw_data.get("instructions"),
        "visibility": raw_data.get("visibility"),
        "public": raw_data.get("public"),
        "comments_allowed": raw_data.get("comments_allowed"),
        "is_published": raw_data.get("is_published"),
        
        "author_id": raw_data.get("author", {}).get("id"),
        "author_username": raw_data.get("author", {}).get("username"),
        "author_scratchteam": raw_data.get("author", {}).get("scratchteam"),
        "author_joined": raw_data.get("author", {}).get("history", {}).get("joined"),
        "author_profile_images": raw_data.get("author", {}).get("profile", {}).get("images", {}),
        
        "image": raw_data.get("image"),
        "images": raw_data.get("images", {}),
        "history": raw_data.get("history", {}),
        "stats": raw_data.get("stats", {}),
        "remix": raw_data.get("remix", {}),
        "tags": raw_data.get("tags", []),
    }
    
    if project_token and project_token != "N/A":
        project_data_url = f"https://projects.scratch.mit.edu/{project_id}?token={project_token}"
        encoded_project_data_url = urllib.parse.quote_plus(project_data_url)
        DATA_URL = f"{BASE_URL}{encoded_project_data_url}"
        print(f"DATA_URL:{DATA_URL}")
        sorted_data["data_url"] = DATA_URL
    else:
        sorted_data["data_url"] = "トークンが見つからなかったため、プロジェクトデータ本体のURLは生成できませんでした。"
        print(f"data_url:トークンなしで生成できませんでした。")

    return jsonify(sorted_data)
print(f"Flask Route: /projects/<int:project_id> (API) を定義しました。")


# 3-4. ダウンロード処理 /dl
@app.route('/dl')
def download_project():
    """data_url (Curlコマンド) を実行し、結果をダウンロードファイルとして返す。"""
    
    # クエリパラメータから data_url を取得
    data_url = request.args.get('data_url')
    print(f"data_url (Curl実行リンク):{data_url}")
    
    if not data_url:
        return "エラー: ダウンロードURLが指定されていません。", 400
    
    # Curlコマンドを実行するリンクへアクセス (つまり、プロジェクトファイルを取得)
    curl_command_url = data_url
    print(f"Curl実行: curl -v -L {curl_command_url}") # ログ出力

    try:
        # data_url (外部Curl実行サービス) へリクエストを送信
        # これにより、外部サービスが Scratch プロジェクトファイルを取得し、その内容を返します。
        dl_response = requests.get(curl_command_url, stream=True)
        dl_response.raise_for_status()
        
        # 取得したデータをバイトストリームとして扱う'''
        file_data = io.BytesIO(dl_response.content)
        
        # プロジェクトIDと拡張子を付けてファイル名を決定
        # プロジェクトIDは data_url からも抽出可能
        import re
        match = re.search(r'projects\.scratch\.mit\.edu/(\d+)', data_url)
        project_id = match.group(1) if match else "unknown"
        filename = f"{project_id}.sb3"
        print(f"ダウンロードファイル名:{filename}")
        
        # ファイルとしてユーザーに送り返す (ダウンロードを強制)
        # Content-Dispositionでダウンロードを指示
        return send_file(
            file_data,
            mimetype="application/x.scratch.sb3",
            as_attachment=True,
            download_name=filename
        )

    except requests.exceptions.RequestException as e:
        error_message = f"プロジェクトファイル取得中にエラーが発生しました: {e}"
        print(f"エラー:{error_message}")
        return f"プロジェクトファイルのダウンロードに失敗しました。トークンの有効期限を確認してください。エラー: {e}", 500

print(f"Flask Route: /dl (ダウンロード) を定義しました。")
print("\n" + "="*40)
print("✨ Flaskアプリの構築完了 ✨")
print("="*40)





@app.route('/mqo', methods=['GET', 'POST']) 
def mqo_converter():
    if request.method == 'POST':
        # --- POST処理（ファイルアップロードと変換）---
        file = request.files.get('file')
        if not file or file.filename == '':
            return 'ファイルが選択されていません', 400

        if file.filename.lower().endswith('.mqo'):
            # ファイルの内容をメモリに読み込み（Shift_JIS と UTF-8 の両方に対応）
            try:
                mqo_content = file.read().decode('shift_jis')
            except UnicodeDecodeError:
                file.seek(0) 
                try:
                    mqo_content = file.read().decode('utf-8')
                except Exception as e:
                    return 'ファイルの読み込みエラー: サポートされていない文字コードです', 500
            
            base_name = os.path.splitext(file.filename)[0]
            
            # MQO解析とOBJ/MTL変換を実行
            try:
                # OBJとMTLの2つの文字列を受け取る
                obj_data, mtl_data = mqo_to_obj_and_mtl(mqo_content, base_name) 
            except Exception as e:
                print(f"MQOパーサー内部エラー（最終版）: {e}")
                return f'サーバー内部エラーが発生しました。エラーログを確認してください。', 500

            # 変換結果をZIPファイルとしてまとめてダウンロードさせる (OBJとMTLを同梱)
            from zipfile import ZipFile
            temp_zip = BytesIO()
            with ZipFile(temp_zip, 'w') as zf:
                # 1. OBJファイルをZIPに追加
                zf.writestr(f"{base_name}.obj", obj_data)
                # 2. MTLファイルをZIPに追加
                zf.writestr(f"{base_name}.mtl", mtl_data)

            temp_zip.seek(0)
            
            download_name = f"{base_name}_model.zip"
            
            # ZIPファイルをダウンロードさせる
            return send_file(
                temp_zip,
                mimetype='application/zip',
                as_attachment=True,
                download_name=download_name
            )
        
        return 'MQOファイルを選択してください', 400

    return render_template('mqo.html')
    
# Wasmファイルアップロード用画面
@app.route('/wasm', methods=['GET'])
def wasm_upload_form():
    """Wasmファイルのアップロード/URL指定フォームを表示する (簡易HTML)"""
    html_form = """
    <!DOCTYPE html>
    <html lang="ja">
    <head>
        <meta charset="UTF-8">
        <title>Wasm言語解析ツール</title>
        <style>body { font-family: sans-serif; }</style>
        <link rel="stylesheet" href="https://kakaomames.github.io/Minecraft-flask-app/static/style.css">
    </head>
    <body>
        <header>
        <h1>ぽけもぐプロジェクト</h1>
        <nav>
            <ul>
                <li><a href="/home">ホーム</a></li>
                <li><a href="/h">GITHUBにセーブデータ保存</a></li>
                <li><a href="/cmd">Webコマンド実行ツール</a></li>
                <br>
                <li><a href="/run?cmd=">直接コマンド実行したい方向け...</a></li>
                <li><a href="/link">URL検索✨</a></li>
                <li><a href="/url-dl">オンラインダウンローダー</a></li>
                <br>
                <li><a href="/ikkatu-url">🔗一括URLダウンローダー🔗</a></li>
                <li><a href="/mqo">📁mqoからobjに変換📁</a></li>
                <li><a href="/games">ゲーム👿</a></li>
                <br>
                <li><a href="/scratch">💻スクラッチのデータ取得🐱</a></li>
                <li><a href="/dl?data_url=">🔗スクラッチデータ(sb3)ダウンローダー🔗</a></li>
                <li><a href="https://kakaomames.github.io/turbowarp/">🧑‍💻スクラッチ🐱</a></li>
                <br>
                <li><a href="/wasm">wasm特定</a></li>
                <li><a href="/wasm2">wasm作成</a></li>
            </ul>
        </nav>
    </header>
        <h1>Wasm言語解析ツール 🔍</h1>
        <p>Wasmバイナリをアップロードするか、URLを指定して、元の言語候補を推測します。</p>
        
        <h2>ファイルアップロード (POST /analyze)</h2>
        <form method="POST" action="/analyze" enctype="multipart/form-data">
            <input type="file" name="file" accept=".wasm" required>
            <input type="submit" value="解析開始 (ファイル)">
        </form>
        
        <hr>
        
        <h2>URL指定 (GET /analyze?link=...)</h2>
        <form method="GET" action="/analyze">
            <input type="url" name="link" placeholder="WasmファイルのURLを入力" required style="width: 300px;">
            <input type="submit" value="解析開始 (URL)">
        </form>
        
        <p>結果はJSON形式で表示されます。</p>
    </body>
    </html>
    """
    return render_template_string(html_form)


# 解析エンドポイント：GET (URL) と POST (ファイル) に対応
@app.route('/analyze', methods=['GET', 'POST'])
def analyze():
    wasm_data = None
    
    # 1. GETリクエストの処理 (?link=URL の場合)
    if request.method == 'GET':
        url = request.args.get('link')
        if not url:
            return jsonify({"error": "GETリクエストの場合、?link=URL パラメータが必要です。"}), 400
        
        data_or_error = fetch_wasm_from_url(url)
        if isinstance(data_or_error, dict) and 'error' in data_or_error:
            # URL取得エラー
            return jsonify(data_or_error), 400
        
        wasm_data = data_or_error
        
    # 2. POSTリクエストの処理 (ファイルアップロードの場合)
    elif request.method == 'POST':
        if 'file' not in request.files or request.files['file'].filename == '':
            return jsonify({"error": "ファイルがアップロードされていません。"}), 400
            
        file = request.files['file']
        wasm_data = file.read()
    
    # 3. Wasmデータの解析
    if wasm_data:
        # Wasm解析ロジックの呼び出し
        analysis_result = analyze_wasm_module(wasm_data)
        
        # データの追加情報
        analysis_result["source_type"] = "URL" if request.method == 'GET' else "File Upload"
        analysis_result["size_bytes"] = len(wasm_data)
        
        # 結果をJSONで返却
        return jsonify(analysis_result)
        
    return jsonify({"error": "処理できないリクエストです。"}), 400


    # --- データをロードするAPI ---
@app.route('/api/load_backup/<string:username>', methods=['GET'])
def load_backup(username):
    """GitHubからセーブデータを取得し、返すAPI"""
    github_url = _get_github_api_url(username)
    print(f"API: load_backup for user {username}")

    try:
        content_info = _get_content_info(github_url)
        
        if content_info is None:
            # ファイルが存在しない場合は、新規作成として空のデータを返す
            return jsonify({"status": "success", "data": {}, "message": f"New save file created for {username}."}), 200
        
        # Base64デコード
        encoded_content = content_info['content']
        decoded_content = base64.b64decode(encoded_content).decode('utf-8')
        save_data = json.loads(decoded_content)
        
        return jsonify({"status": "success", "data": save_data}), 200

    except requests.exceptions.RequestException as e:
        print(f"Error loading backup: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

# --- データを保存するAPI ---
@app.route('/api/save_backup/<string:username>', methods=['POST'])
def save_backup(username):
    """フロントエンドからセーブデータを受け取り、GitHubにコミットするAPI"""
    github_url = _get_github_api_url(username)
    print(f"API: save_backup for user {username}")
    
    data_to_save = request.json.get('save_data', {})
    
    # 1. データをJSON化し、Base64エンコード
    # 📝 バックスラッシュを含むJSON記号はそのままにして欲しいという要望を尊重
    json_data = json.dumps(data_to_save, indent=2, ensure_ascii=False) 
    encoded_content = base64.b64encode(json_data.encode('utf-8')).decode('utf-8')

    # 2. 現在のファイルのSHAを取得 (更新に必要なため)
    current_sha = None
    try:
        content_info = _get_content_info(github_url)
        if content_info:
            current_sha = content_info.get('sha')
    except requests.exceptions.RequestException as e:
        return jsonify({"status": "error", "message": "Failed to check existing file."}), 500

    # 3. GitHub Contents APIへのペイロードを作成
    payload = {
        "message": f"Backup save data for user {username} (from Vercel API)",
        "content": encoded_content,
        "sha": current_sha # 更新の場合は必須
    }

    # 4. GitHubにPUTリクエストでコミット
    try:
        response = requests.put(github_url, headers=HEADERS, data=json.dumps(payload))
        response.raise_for_status() 
        
        return jsonify({"status": "success", "message": f"Backup successful for {username}!"}), 200
    
    except requests.exceptions.RequestException as e:
        print(f"Error saving backup: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


# ----------------------------------------------------------------------
# 3. SocketIO (WebSocket) イベントハンドラ
# ----------------------------------------------------------------------

# クライアントが接続したときのイベント
@socketio.on('connect')
def handle_connect():
    print('Client connected:', request.sid)
    # ここで接続ユーザーに「ようこそ」メッセージなどを送信できます
    # emit('system_message', {'data': 'Welcome!'}, room=request.sid)

# クライアントが切断したときのイベント
@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected:', request.sid)

# 'send_message' という名前のカスタムイベントを受信したときのイベント
# TurboWarpのJS拡張機能側から、このイベント名でデータを送ります。
@socketio.on('send_message')
def handle_chat_message(data):
    # data はクライアントから送られてきた辞書型データ（例: {'user': 'カカオマメ', 'text': 'Hello'}）
    
    # Pythonのコンソールに出力して確認
    user = data.get('user', 'Unknown')
    text = data.get('text', 'No Text')
    print(f"[{user}]: {text}")
    
    # 受け取ったメッセージを、接続している他の全てのクライアントにブロードキャスト（送信）する
    # 'new_message' というイベント名で、元のデータを送信します。
    # この 'new_message' をTurboWarp側で受け取ります。
    socketio.emit('new_message', data, broadcast=True)


# --- データ取得元APIの情報 ---
EXTERNAL_API_URL = 'https://go-friend.com/wp-content/themes/simplicity2-child/map/map_json.php'
# 認証クッキーのテンプレート
COOKIE_TEMPLATE = 'PHPSESSID=test_session_id; pmu_id={pm_id}'
# --- ---------------------- ---

# ズームレベルに応じた緯度・経度の「変化量」を定義（簡易的な計算）
# ズームが小さいほど（遠景）、範囲が広くなる。
ZOOM_DELTA = {
    12: 0.2,   # 広範囲
    13: 0.1,
    14: 0.05,
    15: 0.02,   # 標準的な範囲
    16: 0.01,
    17: 0.005,  # 狭い範囲
    18: 0.002
}

def calculate_bounds(lat, lng, zoom):
    """
    中心座標とズームレベルから、簡易的な境界ボックス座標を計算する。
    """
    # ズームレベルに対応する変化量を取得。デフォルトは15の時の値を使用
    delta = ZOOM_DELTA.get(zoom, ZOOM_DELTA[15])
    print(f"delta:{delta}") # 値を出力

    # 南西 (SW) の座標
    maxswla = lat - delta
    maxswln = lng - delta

    # 北東 (NE) の座標
    maxnela = lat + delta
    maxneln = lng + delta
    
    # 計算結果を辞書で返す
    bounds = {
        'maxswla': maxswla,
        'maxswln': maxswln,
        'maxnela': maxnela,
        'maxneln': maxneln
    }
    print(f"calculated_bounds:{bounds}") # 値を出力
    return bounds


@app.route('/api/listget', methods=['GET'])
def proxy_listget():
    """
    中心座標(lat, lng)とズームレベル(zoom)を受け取り、
    リスト取得(type=listget)リクエストを実行するプロキシエンドポイント。
    """
    params = request.args # GETリクエストのクエリパラメータを取得

    # --- 1. ユーザーからの必須パラメータの取得 ---
    
    try:
        center_lat = float(params.get('lat'))
        center_lng = float(params.get('lng'))
        zoom_level = int(params.get('zoom', 15)) # zoomがなければデフォルト15
    except (TypeError, ValueError):
        return Response(
            json.dumps({"error": "必須パラメータ(lat, lng, zoom)が不正です。"}), 
            status=400, 
            content_type='application/json'
        )

    # 認証情報の設定 (ユーザーIDはデフォルト値またはパラメータから取得)
    pm_id = params.get('pmu_id', '4826388')
    version = params.get('v', '433')
    
    print(f"center_lat:{center_lat}") # 値を出力
    print(f"center_lng:{center_lng}") # 値を出力
    print(f"zoom_level:{zoom_level}") # 値を出力


    # --- 2. 境界ボックスの計算 ---
    
    bounds = calculate_bounds(center_lat, center_lng, zoom_level)

    # --- 3. 外部APIへ送るPOSTデータの準備 ---
    
    # listgetに必要な全てのパラメータを結合
    external_data = {
        'type': 'listget',
        'zoom': zoom_level,
        'version': version,
        'pmu_id': pm_id,
        # 計算された境界ボックスの座標を追加
        **bounds 
        # ここにフィルタリング情報（pm_typeのON/OFFなど）が追加される
    }
    encoded_data = urllib.parse.urlencode(external_data).encode('utf-8')
    print(f"encoded_data:{encoded_data}") # 値を出力
    
    # --- 4. 外部APIへのリクエスト実行（urllib.requestを使用） ---
    
    cookie_header = COOKIE_TEMPLATE.format(pm_id=pm_id)
    print(f"cookie_header:{cookie_header}") # 値を出力
    
    try:
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Cookie': cookie_header,
            'User-Agent': 'Mozilla/5.0 (Custom Flask Proxy)',
            'Content-Length': len(encoded_data)
        }
        
        req = urllib.request.Request(
            url=EXTERNAL_API_URL, 
            data=encoded_data, 
            headers=headers, 
            method='POST'
        )
        
        with urllib.request.urlopen(req) as response:
            external_response_data = response.read()
            status_code = response.getcode()
            content_type = response.info().get('Content-Type')
            
            # 応答をそのままクライアントに返す
            return Response(
                external_response_data, 
                status=status_code, 
                content_type=content_type
            )

    except urllib.error.URLError as e:
        error_message = f"外部APIアクセスエラー: {e.reason}"
        return Response(json.dumps({"error": error_message}), status=500, content_type='application/json')
    except Exception as e:
        error_message = f"予期せぬエラー: {str(e)}"
        return Response(json.dumps({"error": error_message}), status=500, content_type='application/json')






























from flask import Flask, send_from_directory
import os


# プロジェクトのルートディレクトリを静的ファイルのベースとする
# Vercel Lambdaの実行環境では、この app.py が存在するディレクトリがルートになります。
ROOT_DIR = "."
from flask import render_template, request, jsonify
import requests

# --- 【既存のFlaskアプリへ統合する「rdt」パーツ】 ---
# ※ app はすでに存在しているものとします

@app.route('/rdt')
def rdt_index():
    # 状態が変わったときだけログに出す方針
    print("[SYSTEM] 📝 /rdt ページにアクセスがありました")
    return render_template('rdt.html')

@app.route('/api/rdt/get-devices', methods=['POST'])
def rdt_get_devices():
    data = request.json
    user_token = data.get('token')

    if not user_token:
        print("[SYSTEM] ⚠️ RDTエラー: トークンが空です")
        return jsonify({"status": "error", "message": "ログインデータ（トークン）がありません！"}), 400

    print("[SYSTEM] 📝 有効なRDTログインデータを受信しました。デバイスデータを取得します...")

    try:
        # Flask（サーバー側）からGoogle API等を叩くため、CORSは完全回避！
        # headers = { "Authorization": f"Bearer {user_token}" }
        # api_response = requests.get("https://www.googleapis.com/chromoting/v1/devices", headers=headers, timeout=10)
        
        # 模擬的なデバイスデータ
        mock_devices = [
            {
                "deviceId": "host-pc-01",
                "displayName": "俺のメイン開発マシン (RDT)",
                "signalingUrl": "wss://remotedesktop.google.com/connect/direct",
                "connectionTicket": "ticket_rdt_active"
            }
        ]

        print(f"[SYSTEM] 📝 デバイスデータ取得成功: {len(mock_devices)}台")

        return jsonify({
            "status": "success",
            "message": "デバイスデータの取得に成功しました！",
            "devices": mock_devices
        })

    except Exception as e:
        print(f"[SYSTEM] ⚠️ RDT API通信エラー: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500
        
@app.route('/<path:filename>')
def serve_file(filename):
    # もしリクエストされたパスが、既に定義済みのAPIなら、ここを通さずに即座に404を返す（あるいは何もしない）
    if filename in ['xbox-login', 'xbox/games', 'xbox']:
        return "API Route Mismatch", 404

    path = filename.lstrip('/')
    if not os.path.splitext(path)[1]:
        target_html = f"{path}.html"
        template_path = os.path.join(app.template_folder, target_html)
        if os.path.exists(template_path):
            return render_template(target_html)
            
    return "404 Not Found", 404

# @app.route('/<path:filename>')
def serve_fighhle(filename):
    """
    ワイルドカードパス（例: /script.js, /css/style.css）でアクセスされたリクエストに対して、
    プロジェクトのルートディレクトリから対応するファイルを検索し、安全に返します。
    """
    print(f"Request received for file: {filename}")
    
    try:
        # send_from_directoryを使って、安全にファイルを提供する
        # filenameには 'css/style.css' のようなサブディレクトリパスが含まれます
        return send_from_directory(
            ROOT_DIR, # 検索するディレクトリ
            filename, # ファイル名（サブディレクトリを含む）
            as_attachment=False # ファイルをダウンロードさせず、ブラウザに表示させる
        )
    except FileNotFoundError:
        print(f"File not found: {filename}")
        # ファイルが見つからない場合は 404 を返す
        return "File Not Found", 404








# 🚨 環境変数を設定してください
# Vercelのプロジェクト設定でこの変数を定義する必要があります
RENDER_URL = os.environ.get("RENDER_URL", "https://rei-1.onrender.com")




@app.route('/wasm3', methods=['GET'])
def wasm3():
    """最初のURL入力フォームを表示"""
    return render_template('wasmv1.html')


@app.route('/api/compile', methods=['POST'])
def compile_endpoint():
    # 1. クライアントからのデータを受信
    data = request.json
    rust_code = data.get('code', '')
    cargo_toml = data.get('cargo_toml', '') 
    
    # 2. Render サーバーの URL を取得（環境変数から）
    RENDER_URL = os.environ.get('RENDER_URL') 
    
    # 3. Render サーバーに転送するためのペイロードを作成
    transfer_payload = {
        'code': rust_code,
        'cargo_toml': cargo_toml
    }

    # 4. Render サーバーへプロキシ転送
    try:
        render_response = requests.post(
            f"{RENDER_URL}/api/compile",
            json=transfer_payload,
            timeout=55 
        )
        
        # 5. Render からの応答をそのままクライアントに返す
        response_data = render_response.json()
        return jsonify(response_data), render_response.status_code

    except requests.exceptions.RequestException as e:
        # 転送失敗時のエラー処理
        return jsonify({'error': f'Renderサーバーへの接続またはタイムアウトエラー: {str(e)}'}), 503


# /api/status の追加
@app.route('/api/status/<task_id>', methods=['GET'])
def get_status_proxy(task_id):
    """
    クライアントからのポーリングリクエストをRenderサーバーにプロキシする。
    """
    try:
        # Renderの/api/status/<task_id>に問い合わせる
        render_response = requests.get(
            f"{RENDER_URL}/api/status/{task_id}",
            timeout=10 # ポーリングは高速であるべきため、短めのタイムアウト
        )
        
        # Renderからの応答をそのままクライアントに返す
        return jsonify(render_response.json()), render_response.status_code
        
    except requests.exceptions.RequestException as e:
        print(f"Error communicating with Render for status: {e}")
        return jsonify({'status': 'error', 'message': 'Status service (Render) is unavailable.'}), 503
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Internal Vercel error: {e}'}), 500
    
## =========================================================
## 3. ダウンロードプロキシ (ZIPファイルを中継)'''
## =========================================================

@app.route('/api/download/<task_id>', methods=['GET'])
def download_proxy(task_id):
    """
    RenderからのZIPファイルダウンロードを中継するエンドポイント
    """
    if not task_id:
        return flask.jsonify({'error': 'Missing task_id'}), 400

    try:
        # Renderのダウンロードエンドポイントに問い合わせ (ストリーミング推奨だが、ここではrequestsを使用)
        render_response = requests.get(
            f"{RENDER_URL}/api/download/{task_id}",
            stream=True, # ストリーミングを有効に
            timeout=120
        )

        if render_response.status_code != 200:
             # Renderからのエラー応答をそのまま返す
            return flask.Response(
                response=render_response.text,
                status=render_response.status_code,
                mimetype='application/json'
            )

        # 成功の場合、ZIPファイルをストリーミングで中継する
        response = flask.Response(
            flask.stream_with_context(render_response.iter_content(chunk_size=8192)),
            content_type=render_response.headers['Content-Type']
        )
        
        # ファイル名ヘッダーをRenderから受け継ぐ
        download_name = render_response.headers.get('Content-Disposition', f'attachment; filename="wasm_package_{task_id}.zip"')
        response.headers['Content-Disposition'] = download_name
        
        return response

    except requests.exceptions.RequestException as e:
        print(f"Download Proxy Error: {e}")
        return flask.jsonify({'status': 'error', 'message': 'Download service unavailable.'}), 503
    except Exception as e:
        print(f"Internal Download Error: {e}")
        return flask.jsonify({'status': 'error', 'message': 'Internal Error'}), 500







# 隊員のRender WASMサーバーURL
RENDER_URL = 'https://wasm-8mc3.onrender.com'
print(f"RENDER_URL:{RENDER_URL}") # 隊長の指示に従い、値の決定時にprintします

# template_folder='templates' を指定し、Vercelの構成に対応

@app.route('/wasm2')
def serve_html():
    """/wasm2: クライアントHTMLをレンダリングして返す"""
    # templates/wasm.html をレンダリング
    return render_template('wasm.html')

@app.route('/api/rust', methods=['POST'])
def proxy_rust_build():
    """/api/rust: クライアントからのPOSTをRender /rust へ中継し、Task IDを返す"""
    
    # 1. クライアントからのデータを受け取る
    try:
        data = request.get_json(silent=True)
    except:
        return jsonify({"error": "Invalid JSON request."}), 400
    
    # 2. RenderサーバーへPOSTリクエストを中継
    render_endpoint = f"{RENDER_URL}/rust"
    print(f"Proxying POST to:{render_endpoint}") # 値の決定時にprint
    
    try:
        # Vercel -> Render へのリクエスト
        response = requests.post(
            render_endpoint, 
            json=data, 
            headers={'Content-Type': 'application/json'}
        )
        
        # 3. Renderからのレスポンスをそのままクライアントへ返す (JSONとHTTPステータス)
        response_data = response.json()
        print(f"Render response status:{response.status_code}") # 値の決定時にprint
        
        return jsonify(response_data), response.status_code
        
    except requests.exceptions.RequestException as e:
        print(f"Error proxying request to Render:{e}") # 値の決定時にprint
        return jsonify({"error": "Renderサーバーへの接続エラー。 Renderサーバーがダウンしている可能性があります。", "details": str(e)}), 503

@app.route('/api/status', methods=['GET'])
def proxy_status_check():
    """/api/status: クライアントからのGETをRender /status へ中継し、進捗または結果を返す"""
    
    task_id = request.args.get('taskid')
    print(f"Received Task ID:{task_id}") # 値の決定時にprint

    if not task_id:
        return jsonify({"error": "taskidが必要です。"}), 400

    # 1. RenderサーバーへGETリクエストを中継
    render_endpoint = f"{RENDER_URL}/status"
    
    try:
        # Vercel -> Render へのリクエスト
        response = requests.get(
            render_endpoint, 
            params={'taskid': task_id}
        )
        
        # 2. Renderからのレスポンスをそのままクライアントへ返す (JSONとHTTPステータス)
        # 進行中は202、完了は200がRenderから返されるため、それを維持する。
        response_data = response.json()
        print(f"Render status response status:{response.status_code}") # 値の決定時にprint
        
        return jsonify(response_data), response.status_code
        
    except requests.exceptions.RequestException as e:
        print(f"Error proxying status request to Render:{e}") # 値の決定時にprint
        return jsonify({"error": "Renderサーバーへのステータス接続エラー", "details": str(e)}), 503
   


import os
import requests
import base64
import time
from flask import Flask, request, render_template, make_response

# GitHubリポジトリ情報 (ここをカカオマメのリポジトリに合わせてね)
OWNER = "kakaomames" 
REPO = "rei" 
BRANCH = "main" 

# 環境変数からPATを読み込む
PAT = os.environ.get('GAK')
if not PAT:
    # 実際にはここに終了処理やログが必要だが、ここでは警告のみ
    print("⚠️ 警告：環境変数 'GITHUB_PAT' が設定されていません！")
# ----------------------------------------------------


# ----------------------------------------------------
# 2. GitHub API アップロード関数
# ----------------------------------------------------
def github_api_upload(file_data_bytes, repo_file_path, commit_message):
    """
    ファイル内容のバイトデータを受け取り、GitHub API経由でアップロード/更新する。
    """
    if not PAT:
        return False, "PATが設定されていません。"
        
    url = f"https://api.github.com/repos/{OWNER}/{REPO}/contents/{repo_file_path}"
    headers = {
        "Authorization": f"token {PAT}",
        "Accept": "application/vnd.github.v3+json"
    }

    # ファイル内容をBase64文字列にエンコード
    # APIではファイル内容はBase64で送る必要がある
    content_base64 = base64.b64encode(file_data_bytes).decode('utf-8')
    
    # 既存ファイルがあるかチェックし、SHA値を取得（更新処理に必要）
    sha = None
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            # 既存ファイルがあれば、そのSHA値を取得する
            sha = response.json().get("sha")
            print(f"既存ファイルが見つかりました。SHA: {sha}")
    except requests.exceptions.RequestException as e:
        print(f"ファイルチェックエラー: {e}")
        # チェックが失敗しても、新規作成を試行するために続行する場合もあるが、ここではエラーとする
        return False, "GitHub接続エラーが発生しました。"
        
    # ペイロード作成
    payload = {
        "message": commit_message,
        "content": content_base64,
        "branch": BRANCH,
        "sha": sha # 新規作成時はNone、更新時はSHA値
    }

    # PUTリクエストを送信 (ファイルの新規作成/更新)
    response = requests.put(url, headers=headers, json=payload)

    if response.status_code in (200, 201): # 201: 作成成功, 200: 更新成功
        action = "更新" if sha else "作成"
        return True, f"✅ ファイル({repo_file_path})の{action}に成功しました！"
    else:
        error_msg = response.json().get('message', '不明なAPIエラー')
        return False, f"❌ アップロード失敗 (Code: {response.status_code}): {error_msg}"


# ----------------------------------------------------
# 3. Flask ルーティング
# ----------------------------------------------------
@app.route('/github', methods=['GET', 'POST'])
def github_handler():
    # GETリクエストの場合 (ブラウザからのアクセス)
    if request.method == 'GET':
        # 今回はPOST処理がメインなので、ブラウザに説明を表示するシンプルなHTMLを返す
        return render_template('github.html')

    # POSTリクエストの場合 (ファイル受信とGitHubアップロード実行)
    if request.method == 'POST':
        
        # 1. リクエストヘッダーから保存パスを取得
        repo_file_path = request.headers.get('REPOFILEPASS')
        if not repo_file_path:
            return make_response("エラー: リクエストヘッダーに 'REPOFILEPASS' が含まれていません。", 400)

        # 2. ファイルデータ（バイナリ）をリクエストボディから直接取得
        file_data_bytes = request.data
        if not file_data_bytes:
            return make_response("エラー: リクエストボディにファイルデータが含まれていません。", 400)
        
        # 3. コミットメッセージの設定
        
        # ファイル名を取得
        filename = os.path.basename(repo_file_path)
        # 現在時刻を「YYYY-MM-DD HH:MM:SS JST」形式のタイムスタンプにする
        current_timestamp = time.strftime("%Y-%m-%d %H:%M:%S JST", time.localtime())

        # デフォルトのコミットメッセージを生成 (カカオマメの希望形式)
        default_msg = f"chore: {current_timestamp} に {filename} をアップロードしました。"
        
        # リクエストヘッダー 'COMMITMESSAGE' があれば、それを優先する。
        commit_msg = request.headers.get('COMMITMESSAGE', default_msg)
        
        # 4. GitHub APIによるアップロードを実行
        success, message = github_api_upload(
            file_data_bytes=file_data_bytes,
            repo_file_path=repo_file_path,
            commit_message=commit_msg
        )

        # 5. 結果を返す
        if success:
            print(f"🚀 成功: {message}")
            return make_response(message, 201) # 201 Created
        else:
            print(f"🛑 失敗: {message}")
            return make_response(message, 500) # 500 Internal Server Error


import os
import json
import base64
import uuid
import requests
from flask import Flask, request, jsonify



# 隊員、VercelのSettings > Environment Variables でこれを設定してください！ 🫡
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
REPO_OWNER = "kakaomames"
REPO_NAMES = "userdata"

def push_to_github(path, message, content, sha=None):
    url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAMES}/contents/{path}"
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    data = {
        "message": message,
        "content": base64.b64encode(content.encode('utf-8')).decode('utf-8')
    }
    if sha:
        data["sha"] = sha
    
    res = requests.put(url, headers=headers, data=json.dumps(data))
    return res.json()

@app.route('/api/register', methods=['POST'])
def register():
    # --- 受信データ確定 ---
    reg_data = request.json
    username = reg_data.get('username')
    password = reg_data.get('password')
    print(f"username:{username}")
    print(f"password:{password}")

    # --- UUID生成 ---
    new_uuid = str(uuid.uuid4())
    print(f"new_uuid:{new_uuid}")

    # --- 1. manifest.json の更新 ---
    # まずは現在の manifest.json を取得
    manifest_url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAMES}/contents/manifest.json"
    manifest_res = requests.get(manifest_url, headers={"Authorization": f"token {GITHUB_TOKEN}"}).json()
    
    current_manifest = json.loads(base64.b64decode(manifest_res['content']).decode('utf-8'))
    print(f"current_manifest:{current_manifest}")

    # 追記してプッシュ
    current_manifest[username] = new_uuid
    updated_manifest_str = json.dumps(current_manifest, ensure_ascii=False, indent=4)
    push_to_github("manifest.json", f"Add user {username}", updated_manifest_str, manifest_res['sha'])
    print(f"updated_manifest_str:{updated_manifest_str}")

    # --- 2. uuid.json の新規作成 ---
    user_data = {
        "password": password,
        "worlddata": [],
        "created_at": "2025-12-23",
        "system_path": f"userdata\\{new_uuid}\\" # バックスラッシュ死守！
    }
    user_json_str = json.dumps(user_data, ensure_ascii=False, indent=4)
    push_to_github(f"{new_uuid}.json", f"Initialize user data for {username}", user_json_str)
    print(f"user_json_str:{user_json_str}")

    return jsonify({"status": "success", "uuid": new_uuid})



from flask import Flask, request, Response
import requests # curlの代わりにrequestsを使うとヘッダー処理が楽です


@app.route('/proxy')
def proxy():
    # 1. クエリパラメータ 'u' からURLを取得
    target_url = request.args.get('u')
    print(f"target_url: {target_url}")
    
    if not target_url:
        return "URL parameter 'u' is missing", 400

    try:
        # 2. 【ここが重要！】まずリクエストを飛ばして resp を作る
        print("Sending request to target...")
        resp = requests.get(target_url, stream=True, timeout=15)
        print(f"status_code: {resp.status_code}")
        
        # 3. Content-Type を取得
        content_type = resp.headers.get('Content-Type', '')
        print(f"content_type: {content_type}")

        ## --- 4. 「加工工場」スタート！ ---
        if 'text/html' in content_type:
            print("Target is HTML! Starting Modification...")
            
            # HTMLをテキストとして取得
            html_str = resp.text 
            
            # マメ隊員こだわりの設定
            from urllib.parse import urljoin
            base_url = urljoin(target_url, '.') 
            print(f"base_url: {base_url}")
            
            # 【最強のインジェクションコード】
            # baseタグで相対パスを解決し、JSで通信をプロキシ経由に強制する
            injection = f"""
            <ajk src="{base_url}">
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <meta name="proxy-agent" content="Gemini-Programming-Team">
            <link rel="icon" href="https://kakaomames.github.io/rei/logo.png">
            <script src="/fetch.js"></script>
            <script>
            (function() {{
            if (document.getElementById('gemini-log-container')) return;
            const style = document.createElement('style');
            style.innerHTML = '#gemini-log-container{{position:fixed;bottom:20px;right:20px;width:350px;height:250px;background:rgba(0,0,0,0.9);color:#fff;font-family:monospace;font-size:13px;border:2px solid #444;border-radius:10px;padding:10px;z-index:2147483647;display:flex;flex-direction:column;box-shadow:0 8px 30px rgba(0,0,0,0.8);resize:both;overflow:hidden}}#gemini-log-header{{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #444;margin-bottom:8px;padding-bottom:5px;color:#aaa;font-weight:bold}}#gemini-log-content{{flex:1;overflow-y:auto;padding:5px}}.log-entry{{margin-bottom:4px;word-break:break-all;border-bottom:1px solid #222}}.log-INFO{{color:#fff}}.log-WARN{{color:#ffd32a}}.log-ERROR{{color:#ff4d4d;font-weight:bold}}.btn-action{{background:#333;border:1px solid #555;color:#fff;cursor:pointer;padding:2px 8px;border-radius:4px;font-size:10px;margin-left:5px}}';
            document.head.appendChild(style);
            const container = document.createElement('div');
            container.id = 'gemini-log-container';
            container.innerHTML = '<div id="gemini-log-header"><span>🛰️ Gemini Log</span><div><button class="btn-action" id="log-copy-btn">COPY</button><button class="btn-action" id="log-save-btn">SAVE</button><button class="btn-action" id="log-close-btn">✖</button></div></div><div id="gemini-log-content"></div>';
            document.body.appendChild(container);
            window.missionLog = function(t, m) {{
            const c = document.getElementById('gemini-log-content');
            if (!c) return;
            const d = document.createElement('div');
            d.className = 'log-entry log-' + t.toUpperCase();
            d.innerHTML = '[' + new Date().toLocaleTimeString() + '] [' + t.toUpperCase() + '] ' + m;
            c.appendChild(d);
            c.scrollTop = c.scrollHeight;
            }};
            ['log', 'warn', 'error', 'info'].forEach(m => {{
            const o = console[m];
            console[m] = function(...a) {{
            if (a.some(x => typeof x === 'string' && x.includes('post-exception status'))) return;
            const msg = a.map(x => x instanceof Error ? '[ERROR] ' + x.name + ': ' + x.message : typeof x === 'object' ? JSON.stringify(x) : x).join(' ');
            window.missionLog(m === 'log' ? 'INFO' : m.toUpperCase(), msg);
            if (o) o.apply(console, a);
            }};
            }});
            document.getElementById('log-copy-btn').addEventListener('click', () => navigator.clipboard.writeText(document.getElementById('gemini-log-content').innerText));
            document.getElementById('log-save-btn').addEventListener('click', () => {{
            (function(t) {{
            const a = document.createElement('a');
            a.href = URL.createObjectURL(new Blob([t], {{ type: 'text/plain' }}));
            a.download = 'log.txt';
            a.click();
            }})(document.getElementById('gemini-log-content').innerText);
            }});
            document.getElementById('log-close-btn').addEventListener('click', () => {{
            container.remove();
            style.remove();
            }});
            window.missionLog('INFO', '通信確立。最前線仕様で稼働中！🫡');
            }})();
            </script>
            <!--script>
                (function() {{
                    const PROXY_URL = window.location.origin + window.location.pathname + '?u=';

                    // XMLHttpRequestをもぎ取る
                    const orgOpen = XMLHttpRequest.prototype.open;
                    XMLHttpRequest.prototype.open = function(method, url) {{
                        if (typeof url === 'string' && !url.startsWith(window.location.origin)) {{
                            url = PROXY_URL + encodeURIComponent(new URL(url, document.baseURI).href);
                        }}
                        return orgOpen.apply(this, arguments);
                    }};
                    console.log("🚀 Gemini Proxy Engine: Active (Intercepting Network)");
                }})();
            </script-->
            """
            # '''
            # <head> タグを探して、その直後に注入
            if '<head>' in html_str:
                modified_html = html_str.replace('<head>', '<head>' + injection, 1)
            else:
                # headがない場合は先頭に入れる
                modified_html = injection + html_str
                
            print("HTML Modification Complete! 🛠️")
            return Response(modified_html, status=resp.status_code, content_type=content_type)
        # --- ここまでが加工工場 ---

        # 5. HTML以外（画像、CSSなど）はそのまま流し込む
        print("Passing through non-HTML content...")
        return Response(
            resp.content, 
            status=resp.status_code, 
            content_type=content_type
        )

    except Exception as e:
        error_info = str(e)
        print(f"exception: {error_info}")
        return f"Internal Server Error: {error_info}", 500





from flask import Flask, request, jsonify
import json



@app.route('/format', methods=['GET', 'POST'])
def format_json():
    # 1. データの取得
    raw_input = None
    print(f"request_method: {request.method}")

    if request.method == 'POST':
        # POSTの場合: bodyの {"json": (data)} から取得
        payload = request.get_json()
        print(f"payload: {payload}")
        raw_input = payload.get('json')
    else:
        # GETの場合: クエリパラメータ ?json= から取得
        raw_input = request.args.get('json')
    
    print(f"raw_input: {raw_input}")

    if not raw_input:
        return jsonify({"error": "No JSON data provided"}), 400

    try:
        # 2. 文字列ならパース、辞書ならそのまま
        if isinstance(raw_input, str):
            data = json.loads(raw_input)
        else:
            data = raw_input
        print(f"parsed_data: {data}")

        # 3. 整形（インデント付き文字列にする）
        pretty_output = json.dumps(data, indent=4, ensure_ascii=False)
        print(f"pretty_output_length: {len(pretty_output)}")

        # 4. レスポンス（そのままテキストとして返すかJSONで返すか選択可能）
        return pretty_output
        
    except Exception as e:
        print(f"error: {str(e)}")
        return jsonify({"error": "Invalid JSON format"}), 400


from flask import Flask, request, jsonify
import json
import pprint



# どんなパスで来ても「path」変数として受け取る魔法の設定だ！

@app.route('/oooo/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def deep_spy(path):
    # パスが確定したぞ！
    print(f"\npath: {path}")
    
    print("\n" + "="*50)
    print("🚀 ターゲット接近！全データを抽出中...")
    print("="*50)

    # 1. 物理的な接続情報
    remote_addr = request.remote_addr
    print(f"remote_addr: {remote_addr}")
    
    # 2. 通信プロトコルとメソッド
    protocol = request.environ.get('SERVER_PROTOCOL')
    print(f"protocol: {protocol}")
    method = request.method
    print(f"method: {method}")

    # 3. HTTPヘッダー（生の状態に近い辞書）
    all_headers = dict(request.headers)
    print(f"all_headers: {all_headers}")

    # 4. 【深淵】WSGI環境変数
    environ_data = {}
    for key, value in request.environ.items():
        if isinstance(value, (str, int, float, bool, list, dict)):
            environ_data[key] = value
        else:
            environ_data[key] = str(value)
    # 膨大なのでここでは決定通知のみ
    print(f"environ_data: (Collected {len(environ_data)} items)")

    # 5. ボディ（生データ）
    raw_data = request.get_data().decode('utf-8', errors='replace')
    print(f"raw_data: {raw_data}")

    # 6. 究極の報告書作成
    full_report = {
        "summary": {
            "msg": "カカオマメ隊員、ターゲットを完全に補足したぞ！",
            "path": path,
            "method": method
        },
        "network": {
            "remote_ip": remote_addr,
            "host": request.host,
            "is_https": request.is_secure,
            "protocol": protocol
        },
        "headers": all_headers,
        "content": {
            "query": dict(request.args),
            "cookies": dict(request.cookies),
            "raw_body": raw_data,
            "json": request.get_json(silent=True)
        },
        "system_deep_environ": environ_data 
    }
    # reportの完成を出力
    print(f"full_report: generated")

    return json.dumps(full_report, indent=4, ensure_ascii=False), 200, {'Content-Type': 'application/json'}



GITHUB_OWNER = "kakaomames"
GITHUB_REPO = "cmd-lines"
# --- WASM工場セクション ---

@app.route('/c-wasm')
def c_wasm_page():
    # 隊員の操縦席（フロントエンド）を表示
    return render_template('c-wasm.html')

@app.route('/c-post', methods=['POST'])
def c_post():
    data = request.json
    c_code = data.get('code')
    
    if not c_code:
        return jsonify({"error": "コードが空だぞ、隊員！"}), 400

    # 1. GitHub上の既存ファイルの情報を取得（更新にはSHAが必要なんだな）
    file_path = f"c/engine.cpp" # pokeque/c/engine.cpp になるぞ
    api_url = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/contents/{file_path}"
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }

    # SHA（ファイルの指紋）を取得して、上書きできるようにする
    res = requests.get(api_url, headers=headers)
    sha = res.json().get('sha') if res.status_code == 200 else None
    print(f"target_sha: {sha}") # 隊員ルール：値をプリント！

    # 2. C++コードをBase64エンコード（GitHub APIの決まりだ！）
    encoded_code = base64.b64encode(c_code.encode('utf-8')).decode('utf-8')
    
    # 3. GitHubへPush！
    payload = {
        "message": "WASM factory: New C++ source push",
        "content": encoded_code,
        "branch": "main"
    }
    if sha:
        payload["sha"] = sha # 既存ファイルがある場合はSHAをセット

    push_res = requests.put(api_url, headers=headers, json=payload)
    print(f"push_status: {push_res.status_code}") # 隊員ルール：ステータスをプリント！

    if push_res.status_code in [200, 201]:
        return jsonify({"success": True, "message": "GitHub工場に材料（C++）を届けたぞ！Actionsの起動を待て！🚀"})
    else:
        return jsonify({"error": "Push失敗！", "details": push_res.json()}), 500

# --- セクション終了 ---



from flask import Flask, render_template, request
import urllib.request
import ssl

COMPANION_BASE = "https://atwck4j0x.localto.net/"
AUTH_KEY = "ABCdef1234567890"
context = ssl._create_unverified_context()





@app.route('/watch')
def watch():
  video_id = request.args.get("v")
  print(f"video_id determined: {video_id}")

  # 1. video_id が無い場合はエラーを返す
  if not video_id:
    return "IDを入れてくれ！", 400

  try:
    # 2. YouTubeの動画URLを組み立てる
    youtube_url = f"https://xeroxapp032.vercel.app/proxy?u=https://www.youtube.com/watch?v={video_id}"
    print(f"Redirecting to: {youtube_url}")

    # 3. 組み立てたURLにリダイレクトする
    return redirect(youtube_url)

  except Exception as e:
    print(f"❌ エラー: {e}")
    return f"エラーが発生したぞ！: {e}", 500











import requests
from flask import request, Response

# ... 既存の 2040 行 ...

@app.route('/deno/', defaults={'path': ''})
@app.route('/deno/<path:path>')
def deno_proxy(path):
    # 家の Cloudflare Tunnel URL
    HOME_URL = "https://evaluated-genome-ips-commission.trycloudflare.com"
    
    # 1. iPadからのリクエストを家のPCへ転送
    # ※ /deno/abc -> https://.../abc へ変換
    target_url = f"{HOME_URL}/{path}"
    
    # クエリパラメータ（?v=...など）も引き継ぐ
    res = requests.request(
        method=request.method,
        url=target_url,
        headers={k: v for k, v in request.headers if k.lower() != 'host'},
        data=request.get_data(),
        cookies=request.cookies,
        allow_redirects=False,
        params=request.args,
        verify=False # 自己署名証明書なので検証スキップ
    )

    # 2. 家からのレスポンスをiPadにそのまま返す
    excluded_headers = ['content-encoding', 'content-length', 'transfer-encoding', 'connection']
    headers = [(name, value) for (name, value) in res.raw.headers.items()
               if name.lower() not in excluded_headers]

    return Response(res.content, res.status_code, headers)



# --- 最高品質・API偵察システム (強化版) ---
# YouTubeの主要なitagを網羅。313(4K)から順に、AV1/VP9/H.264を網羅！
VIDEO_PRIORITY = [
    313, 401, 305, # 4K (VP9/AV1)
    271, 400, 304, # 2K
    137, 248, 399, 303, 299, # 1080p
    136, 247, 398, 302, 298, # 720p
    135, 244, 397, # 480p
    134, 243, 396, # 360p
    18, 22 # 混合(MP4)
]
AUDIO_PRIORITY = [251, 141, 140, 139]
VIDEO_oisogiPRIORITY = [18]
AUDIO_oisogiPRIORITY = []

def fetch_smart_api(video_id, itag_list, index=0):
    if index >= len(itag_list):
        print("status:FAILURE # 全てのitagが沈黙")
        return jsonify({
            "status": "error",
            "message": "No valid itag found after full search",
            "video_id": video_id
        }), 404

    current_itag = itag_list[index]
    HOME_BASE = "https://evaluated-genome-ips-commission.trycloudflare.com"
    target_url = f"{HOME_BASE}/latest_version?id={video_id}&itag={current_itag}"
    
    print(f"📡 偵察中 (itag:{current_itag}): {target_url}")

    try:
        # 302を追いかけずにヘッダーだけ見る
        resp = requests.get(target_url, timeout=10, verify=False, allow_redirects=False)
        
        # 1. 成功（リダイレクト先がある場合）
        if resp.status_code == 302:
            final_url = resp.headers.get('Location')
            print(f"✅ FOUND itag:{current_itag}")
            return jsonify({
                "status": "success",
                "video_id": video_id,
                "itag": current_itag,
                "url": final_url
            })

        # 2. テキストでエラーが返った場合
        elif resp.status_code == 200:
            msg = resp.text
            if any(kw in msg for kw in ["No itag found", "Invalid", "Please"]):
                print(f"⚠️ itag:{current_itag} は拒否されました: {msg.strip()}")
            else:
                # テキスト自体がURLの可能性
                return jsonify({
                    "status": "success",
                    "video_id": video_id,
                    "itag": current_itag,
                    "url": msg.strip()
                })

        return fetch_smart_api(video_id, itag_list, index + 1)

    except Exception as e:
        print(f"💥 通信エラー (itag:{current_itag}): {e}")
        return fetch_smart_api(video_id, itag_list, index + 1)

# APIエンドポイント'''
@app.route('/api/v/<video_id>')
def api_video(video_id):
    return fetch_smart_api(video_id, VIDEO_PRIORITY)


def fetch_all_oisogi_itags(video_id, itag_list):
    """ 指定されたリストの全itagを調査し、有効なものをすべてリストで返す """
    valid_results = []
    HOME_BASE = "https://evaluated-genome-ips-commission.trycloudflare.com"

    for itag in itag_list:
        target_url = f"{HOME_BASE}/latest_version?id={video_id}&itag={itag}"
        print(f"🔍 索敵中 (itag:{itag})...")

        try:
            # タイムアウトを短め(3秒)にしてサクサク回すのがコツ
            resp = requests.get(target_url, timeout=10, verify=False, allow_redirects=False)
            
            if resp.status_code == 302:
                url = resp.headers.get('Location')
                valid_results.append({"itag": itag, "url": url})
                print(f"✅ 発見: itag:{itag}")
            elif resp.status_code == 200 and urlparse(resp.text).scheme in ["http", "https"]:
                valid_results.append({"itag": itag, "url": resp.text.strip()})
                print(f"✅ 発見: itag:{itag}")
                
        except Exception as e:
            print(f"⚠️ itag:{itag} 通信失敗: {e}")
            continue # 失敗しても次へ

    return valid_results

@app.route('/api/v1/oisogi/<video_id>')
def api_get_oisogi_streams(video_id):
    print(f"🚀 動画 {video_id} の全ストリーム情報を収集中...")
    
    # 映像と音声を別々にフルスキャン
    video_data = fetch_all_oisogi_itags(video_id, VIDEO_oisogiPRIORITY)
    
    return jsonify({
        "status": "success",
        "video_id": video_id,
        "streams": {
            "video": video_data, # itag: 399 等がここに入る
            "audio": video_data, # itag: 251 等がここに入る
            "legacy": fetch_all_oisogi_itags(video_id, [18]) # 音声映像合体版
        },
        "count": {
            "video": len(video_data),
            "audio": len(video_data)
        }
    })


@app.route('/api/v1/kobetu/<video_id>/<itag>')
def api_get_kobetu_streams(video_id, itag):
    print(f"🚀 個別スキャン開始: ID={video_id}, itag={itag}")
    
    # 1. itagを数値のリストに変換
    # URLからは文字列で来るので int() にして [ ] で囲む
    try:
        target_itag_list = [int(itag)]
        print(f"target_itag_list:{target_itag_list}") # ログ出力
    except ValueError:
        return jsonify({"status": "error", "message": "itagが数値じゃないぞ！"}), 400

    # 2. 指定されたitagだけを狙い撃ち！
    # ここで [18] と書かずに、target_itag_list を渡すのがポイントだ！
    specific_data = fetch_all_oisogi_itags(video_id, target_itag_list)
    
    return jsonify({
        "status": "success",
        "video_id": video_id,
        "streams": {
            "video": specific_data,
            "audio": specific_data,
            "legacy": specific_data  # 全て指定のitag(例えば140)の結果にする
        },
        "count": {
            "total": len(specific_data)
        }
    })



def fetch_all_valid_itags(video_id, itag_list):
    """ 指定されたリストの全itagを調査し、有効なものをすべてリストで返す """
    valid_results = []
    HOME_BASE = "https://evaluated-genome-ips-commission.trycloudflare.com"

    for itag in itag_list:
        target_url = f"{HOME_BASE}/latest_version?id={video_id}&itag={itag}"
        print(f"🔍 索敵中 (itag:{itag})...")

        try:
            # タイムアウトを短め(3秒)にしてサクサク回すのがコツ
            resp = requests.get(target_url, timeout=10, verify=False, allow_redirects=False)
            
            if resp.status_code == 302:
                url = resp.headers.get('Location')
                valid_results.append({"itag": itag, "url": url})
                print(f"✅ 発見: itag:{itag}")
            elif resp.status_code == 200 and urlparse(resp.text).scheme in ["http", "https"]:
                valid_results.append({"itag": itag, "url": resp.text.strip()})
                print(f"✅ 発見: itag:{itag}")
                
        except Exception as e:
            print(f"⚠️ itag:{itag} 通信失敗: {e}")
            continue # 失敗しても次へ

    return valid_results

@app.route('/api/v1/<video_id>')
def api_get_all_streams(video_id):
    print(f"🚀 動画 {video_id} の全ストリーム情報を収集中...")
    
    # 映像と音声を別々にフルスキャン
    video_data = fetch_all_valid_itags(video_id, VIDEO_PRIORITY)
    audio_data = fetch_all_valid_itags(video_id, AUDIO_PRIORITY)
    
    return jsonify({
        "status": "success",
        "video_id": video_id,
        "streams": {
            "video": video_data, # itag: 399 等がここに入る
            "audio": audio_data, # itag: 251 等がここに入る
            "legacy": fetch_all_valid_itags(video_id, [18, 22]) # 音声映像合体版
        },
        "count": {
            "video": len(video_data),
            "audio": len(audio_data)
        }
    })


from flask import Flask, request, redirect, render_template
from github import Github, GithubException
import json
import os



# --- 隊員の設定エリア ---
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
USER_NAME = "kakaomames" # 隊員の名前！
REPO_A = f"{USER_NAME}/mission-control"
REPO_B = f"{USER_NAME}/mission-storage"
# -----------------------

g = Github(GITHUB_TOKEN)

def get_or_create_repo(full_repo_name, init_file, init_content):
    try:
        repo = g.get_repo(full_repo_name)
    except GithubException:
        user = g.get_user()
        repo_short_name = full_repo_name.split('/')[-1]
        repo = user.create_repo(repo_short_name, private=False)
        repo.create_file(init_file, "Initial mission file", init_content)
    return repo

@app.route('/yt-dlp')
def indehhyx():
    return render_template('yt-dlp.html')

@app.route('/add_url', methods=['POST'])
def add_yyyurl():
    target_url = request.form.get('url')
    if not target_url: return "URL error", 400

    try:
        repo_a = get_or_create_repo(REPO_A, "pending.json", "[]")
        contents = repo_a.get_contents("pending.json")
        data = json.loads(contents.decoded_content.decode())
        
        # 値が変わったのでログ（コミットメッセージ）に出す！
        data.append({"url": target_url, "status": "pending"})

        repo_a.update_file(
            contents.path,
            f"ACTION: {target_url} を pending.json に追加！",
            json.dumps(data, indent=2),
            contents.sha
        )

        return redirect("/redirect_page.html")
    except Exception as e:
        return f"エラー発生！隊長に報告を：{str(e)}", 500


@app.route('/yt', methods=['GET'])
def get_youtube_html():
    target_url = request.args.get('url')
    if not target_url:
        return jsonify({"status": "error", "message": "URLがないぞ、隊員！"}), 400

    access_token = get_access_token()
    script_id = os.environ.get("GSI")
    
    # Scripts API エンドポイント
    api_url = f"https://script.googleapis.com/v1/scripts/{script_id}:run"
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    # 隊長指定のJSON構造
    payload = {
        "function": "YTHTML",
        "parameters": [target_url],
        "devMode": True
    }
    
    try:
        response = requests.post(api_url, headers=headers, json=payload)
        # 値の変化を報告
        print(f"[MISSION_LOG] GAS APIレスポンスステータス: {response.status_code}")
        
        # GASの実行結果をそのまま返す
        # 1行で返ってくる巨大HTML(kekka)も、jsonifyが適切に処理します
        return jsonify(response.json())
        
    except Exception as e:
        print(f"[ERROR] {str(e)}")
        return jsonify({"status": "fatal_error", "details": str(e)}), 500




@app.errorhandler(404)
def page_not_found(e):
    # リクエストされたパスを取得（例: /fish）
    path = request.path.lstrip('/')
    
    # 拡張子がない場合のみ、.htmlを付けてファイルを探す
    if not os.path.splitext(path)[1]:
        target_html = f"{path}.html"
        # templatesフォルダ内にそのファイルが存在するかチェック
        template_path = os.path.join(app.template_folder, target_html)
        
        if os.path.exists(template_path):
            mission_log("REDIRECT", f"自動マッチング成功: /{path} -> {target_html}")
            return render_template(target_html)
    
    mission_log("ERROR", f"ページが見つかりません: {path}")
    return "404 Not Found", 404


@app.route('/taiko', methods=['GET'])
def taiko():
    """survivalraceを表示"""
    return render_template('taiko.html')



@app.route('/fish', methods=['GET'])
def fish():
    """fishを表示"""
    return render_template('fish.html')


@app.route('/aa', methods=['GET'])
def asciiart():
    """fishを表示"""
    return render_template('AA.html')




import base64
import json
from flask import Flask, request, jsonify
import requests



def decode_base64_json(data_str):
    """Base64エンコードされたJSON文字列をデコードして辞書にするヘルパー関数"""
    if not data_str:
        return {}
    try:
        # Base64デコード -> 文字列デコード -> JSONパース
        decoded_bytes = base64.b64decode(data_str)
        decoded_str = decoded_bytes.decode('utf-8')
        return json.loads(decoded_str)
    except Exception as e:
        # パースに失敗した場合は空の辞書を返す（またはエラーハンドリング）
        return {}

@app.route('/posts', methods=['POST', 'GET'])
def proxy_postsjjjjj():
    # 1. クエリパラメータから各値を取得
    target_url = request.args.get('u')
    body_b64 = request.args.get('body')
    header_b64 = request.args.get('header')

    # URLがない場合はエラー
    if not target_url:
        return jsonify({"error": "Missing target URL ('u' parameter)"}), 400

    # 2. Base64 & JSON デコード
    json_body = decode_base64_json(body_b64)
    headers = decode_base64_json(header_b64)

    try:
        # 3. ターゲットURLへPOSTリクエストを送信
        # json=引数を使うと、自動的にContent-Type: application/jsonが設定されます
        response = requests.post(target_url, json=json_body, headers=headers, timeout=10)
        
        # 4. ターゲットからのレスポンスをそのまま返す
        return (response.text, response.status_code, response.headers.items())

    except requests.exceptions.RequestException as e:
        return jsonify({"error": "Failed to connect to target URL", "details": str(e)}), 500





@app.route('/monkeymart', methods=['GET'])
def monkeymart():
    """monkeymartを表示"""
    return render_template('monkeymart.html')
 
 
@app.route('/blockbreaker', methods=['GET'])
def blockbreaker():
    """blockbreakerを表示"""
    return render_template('blockbreaker.html')

@app.route('/survivalrace', methods=['GET'])
def survivalrace():
    """survivalraceを表示"""
    return render_template('survivalrace.html')
# survivalrace
# /pescape-road
@app.route('/pescape-road', methods=['GET'])
def pescape_road():
    """pescape-roadを表示"""
    return render_template('pescape-road.html')
    
 
@app.route('/pokemonquest', methods=['GET'])
def pokeque():
    """最初のURL入力フォームを表示"""
    return render_template('pokemonquest.html')






# ========================================
# 🎖 Gemini programming隊・静的ビルドセクション
# ========================================
import json

def build_static_site():
    print("🛠 ビルド作戦開始...")
    
    # ページリスト（作成したルートをここに追加していく）
    # 例: HTMLが埋め込まれているルートやテンプレートを呼び出すルート
    pages = {
        "/": "index.html",
        "/indexss": "indexss.html",
        "/license": "license.html",
        # ポケモンクエスト用データ
        "/api/data": "data.json" 
    }

    with app.test_client() as client:
        for path, target_file in pages.items():
            print(f"Target determined: {path} -> {target_file}")
            response = client.get(path)
            
            if response.status_code == 200:
                # バイナリモードで保存（画像やHTML両方対応）
                with open(target_file, "wb") as f:
                    f.write(response.data)
                print(f"a:{target_file} # ファイル確定しました")
            else:
                print(f"⚠️ Warning: {path} status code is {response.status_code}")

if __name__ == '__main__':
    # GitHub Actions環境（環境変数）の確認
    is_actions = os.environ.get("GITHUB_ACTIONS") == "true"
    print(f"is_actions: {is_actions}")

    if is_actions:
        print("🤖 GitHub Actionsモードで起動。静的ファイルを生成します。")
        build_static_site()
        print("✅ 全てのレンダリングが完了しました。")
    else:
        # Vercelやローカル用の通常起動
        print("🚀 サーバーモードで起動します。")
        # 以前の指示通り、ポート番号を確定
        port_val = int(os.environ.get("PORT", 5000))
        print(f"port_val: {port_val}")
        
        # SocketIOで起動（allow_unsafe_werkzeug=Trueを忘れずに！）
        # app.run(app, ...) ではなくこちら！
        app.run(debug=True, host='0.0.0.0', port=port_val)
        socketio.run(app, debug=True, host='0.0.0.0', port=port_val, allow_unsafe_werkzeug=True)
