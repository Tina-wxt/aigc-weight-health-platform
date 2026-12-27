# -*- coding: utf-8 -*-
import os
import time
import base64
import json
import wave
import io
from websocket import create_connection, ABNF
from enum import IntEnum
from auth_util import gen_sign_headers
voices = {
    "ShortTTS": [
        "vivoHelper", "yunye", "wanqing", "xiaofu",
        "yige_child", "yige", "yiyi", "xiaoming"
    ],
    "LongTTS": [
        "vivoHelper", "x2_yige", "x2_yige_news", "x2_yunye",
        "x2_yunye_news", "x2_M02", "x2_M05", "x2_M10",
        "x2_F163", "x2_F25", "x2_F22", "x2_F82"
    ],
    "Humanoid": [
        "F245_natural", "M24", "M193", "GAME_GIR_YG",
        "GAME_GIR_MB", "GAME_GIR_YJ", "GAME_GIR_LTY",
        "YIGEXIAOV", "FY_CANTONESE", "FY_SICHUANHUA", "FY_MIAOYU"
    ]
}

# class Humanoid(obejct):
#     F245_natural = "F245_natural" #知性柔美0
# 	M24 = "M24" #俊朗男声1
#  	M193 = "M193" #理性男声2
# 	GAME_GIR_YG = "GAME_GIR_YG" #游戏少女3
# 	GAME_GIR_MB = "GAME_GIR_MB" #游戏萌宝4
# 	GAME_GIR_YJ = "GAME_GIR_YJ" #游戏御姐5
# 	GAME_GIR_YJ = "GAME_GIR_LTY" #电台主播6
# 	YIGEXIAOV = "YIGEXIAOV" #依格7
# 	FY_CANTONESE = "FY_CANTONESE"#粤语8
# 	FY_SICHUANHUA = "FY_SICHUANHUA" #四川话9
# 	FY_MIAOYU = "FY_MIAOYU" #苗语10

# chosen_voice = voices['ShortTTS'][1] 
chosen_voice = voices['LongTTS'][4] 
# chosen_voice = voices['Humanoid'][9] 
class AueType(IntEnum):
    PCM = 0
    OPUS = 1

class TTS:
    def __init__(self, app_id=None, app_key=None, engineid='tts_humanoid_lam'):
        self._appid = app_id or os.getenv('APP_ID')
        self._app_key = app_key or os.getenv('APP_KEY')
        self._engineid = engineid
        self._ws = None

    def open(self, domain="wss://api-ai.vivo.com.cn"):
        uri = "/tts"
        system_time = str(int(time.time()))
        params = {
            "engineid": self._engineid,
            "system_time": system_time,
            "user_id": "userX",
            "model": "modelX",
            "product": "productX",
            "client_version": "0",
            "system_version": "0",
            "package": "packageX",
            "sdk_version": "0",
            "android_version": "9"
        }
        headers = gen_sign_headers(app_id=self._appid, app_key=self._app_key, method='GET', uri=uri, query=params)
        headers["vaid"] = "123456789"

        param_str = '?' + '&'.join(f'{k}={v}' for k, v in params.items())
        url = domain + uri + param_str
        print("Connecting to:", url)
        try:
            self._ws = create_connection(url, header=headers)
        except Exception as e:
            print("Connection error:", e)
            return None
        code, data = self._ws.recv_data(True)
        return self._ws

    def gen_radio(self, text='你好', vcn=chosen_voice, aue=AueType.PCM, extra={}):
        if self._ws is None:
            print("WebSocket未连接")
            return None
        obj = {
            "speed": 60,
            "text": base64.b64encode(text.encode('utf-8')).decode('utf-8'),
            "auf": 'audio/L16;rate=24000',
            "vcn": vcn,
            "volume": 30,
            "aue": aue,
            "sfl": 1,
            "reqId": int(round(time.time() * 1000))
        }
        obj.update(extra)
        self._ws.send(json.dumps(obj))
        print("请求文本发送完毕:", json.dumps(obj))
        audio_buff = b''
        while True:
            code, data = self._ws.recv_data(True)
            if code == ABNF.OPCODE_PONG:
                continue
            elif code == ABNF.OPCODE_CLOSE:
                print('连接关闭')
                break
            elif code == ABNF.OPCODE_TEXT:
                jre = json.loads(data)
                if jre.get("error_code", -1) != 0:
                    print("接口错误:", jre)
                    break
                if 'data' not in jre:
                    print("无音频数据，继续接收...")
                    continue
                audio_chunk = base64.b64decode(jre["data"].get("audio", ""))
                audio_buff += audio_chunk
                if jre["data"].get("status") == 2:  # 完成
                    print("合成完成")
                    break
            else:
                print("未知数据类型:", code)
                break
        return audio_buff


def pcm2wav(pcmdata: bytes, channels=1, bits=16, sample_rate=24000):
    if bits % 8 != 0:
        raise ValueError("bits % 8 must == 0. now bits:" + str(bits))
    io_fd = io.BytesIO()
    wavfile = wave.open(io_fd, 'wb')
    wavfile.setnchannels(channels)
    wavfile.setsampwidth(bits // 8)
    wavfile.setframerate(sample_rate)
    wavfile.writeframes(pcmdata)
    wavfile.close()
    io_fd.seek(0)
    return io_fd

import pyaudio

def play_wav_io(wav_io):
    wav_io.seek(0)
    wf = wave.open(wav_io, 'rb')
    p = pyaudio.PyAudio()
    stream = p.open(format=p.get_format_from_width(wf.getsampwidth()),
                    channels=wf.getnchannels(),
                    rate=wf.getframerate(),
                    output=True)
    chunk = 1024
    data = wf.readframes(chunk)
    while data:
        stream.write(data)
        data = wf.readframes(chunk)
    stream.stop_stream()
    stream.close()
    p.terminate()

if __name__ == '__main__':
    APP_ID = '2025765844'
    APP_KEY = 'YOUR_IFLYTEK_APP_KEY'

    # tts = TTS(app_id=APP_ID, app_key=APP_KEY, engineid='tts_humanoid_lam')
    tts = TTS(app_id=APP_ID, app_key=APP_KEY, engineid='short_audio_synthesis_jovi')
    if tts.open() is None:
        print("连接失败")
        exit(1)
    pcm_data = tts.gen_radio(text='🎤 语音功能已激活！请点击麦克风开始对话，我正在准备为您提供个性化的健康指导d', vcn=chosen_voice)
    if pcm_data:
        wav_io = pcm2wav(pcm_data)
        with open('hai.wav', 'wb') as f:
            f.write(wav_io.read())
        print("开始播放...")
        play_wav_io(wav_io)
        print("播放结束")
    else:
        print("未获取到音频数据")
