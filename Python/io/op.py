#!/usr/bin/env python
# encoding: utf-8

import requests
import base64
import json
from auth_util import gen_sign_headers
import time
APP_ID = '2025765844'
APP_KEY = 'YOUR_IFLYTEK_APP_KEY'
SUBMIT_URI = '/api/v1/task_submit'
QUERY_URI = '/api/v1/task_progress'
DOMAIN = 'api-ai.vivo.com.cn'

def submit():
    method = 'POST'
    params = {}
    data = {
        'height': 1024,
        'width': 768,
        'prompt': '一个健康平台的海报',
        'styleConfig': '7a0079b5571d5087825e52e26fc3518b',
        'userAccount': 'thisistestuseraccount',
        'dataId': 'test123456abcdef',  # 添加唯一ID字段
        'businessCode': 'pc'
    }

    headers = gen_sign_headers(APP_ID, APP_KEY, method, SUBMIT_URI, params)
    headers['Content-Type'] = 'application/json'

    url = f'https://{DOMAIN}{SUBMIT_URI}'
    response = requests.post(url, data=json.dumps(data), headers=headers)
    if response.status_code == 200:
        res = response.json()
        print('提交响应：', res)
        if res.get('code') == 200 or res.get('code') == '200':
            return res['result']['task_id']
        else:
            print('提交接口返回错误码:', res.get('code'), res.get('msg'))
    else:
        print(response.status_code, response.text)
    return None


def progress(task_id, timeout=300, interval=10):
    import json
    start_time = time.time()

    while True:
        method = 'GET'
        params = {'task_id': task_id}
        headers = gen_sign_headers(APP_ID, APP_KEY, method, QUERY_URI, params)
        uri_params = '&'.join([f'{k}={v}' for k, v in params.items()])
        url = f'https://{DOMAIN}{QUERY_URI}?{uri_params}'

        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            res = response.json()
            print(json.dumps(res, indent=2, ensure_ascii=False))
            status = res.get("result", {}).get("status")
            print(f'当前状态：{status}，耗时：{round(time.time() - start_time)} 秒')

            if str(res.get('code')) == '200':
                result = res.get('result', {})
                status = result.get('status')
                print(f'当前状态：{status}，耗时：{round(time.time() - start_time)} 秒')

                if status == 2:
                    print('✅ 任务完成')
                    print('图片地址：', result['images_url'][0])
                    return result
                elif status in (3, 4):
                    print('任务失败或被取消')
                    return None
                else:
                    eta = result.get('task_eta', 5)
                    print(f'等待中（预计 {eta} 秒）...')
            else:
                print('接口错误：', res.get("msg"))
        else:
            print('请求失败:', response.status_code, response.text)

        if time.time() - start_time > timeout:
            print('⏱️ 等待超时')
            return None

        time.sleep(interval)



if __name__ == '__main__':
    task_id = submit()
    if task_id:
        print(f'任务ID: {task_id}')
        progress(task_id)  
    else:
        print('提交失败')


