# -*- coding: utf-8 -*-
"""节流：线上图片还新就跳过本次渲染，把刷新频率降到约 30 分钟一次。

Workflow 每 5 分钟被 Cloudflare Worker 触发一次，本脚本读线上 frame.png 的
Last-Modified（= 上一次真正发布成功的时间），只有距现在超过 INTERVAL_MIN 分钟
才继续渲染部署，否则写入 run=false 让后续步骤全部跳过。

用"线上图片年龄"而不是"上次运行时间"来判定，好处是：如果 Pages 卡住没发布，
年龄会一直变大，下一次触发就会重新部署，相当于自动重试。
"""
import os
import sys
import time
import urllib.request
from email.utils import parsedate_to_datetime

URL = "https://ddseraph.github.io/frame.png"
INTERVAL_MIN = int(os.environ.get("INTERVAL_MIN", "25"))


def image_age_seconds():
    """返回线上图片年龄（秒）；读取失败返回 None。"""
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        req = urllib.request.Request(
            URL,
            method="HEAD",
            headers={"Cache-Control": "no-cache", "Pragma": "no-cache",
                     "User-Agent": "bulletin-gate"},
        )
        with opener.open(req, timeout=20) as resp:
            last_modified = resp.headers.get("Last-Modified")
            if not last_modified:
                return None
            published = parsedate_to_datetime(last_modified).timestamp()
            return time.time() - published
    except Exception as exc:  # 网络异常时宁可多渲染一次
        print("读取线上图片失败，本次照常渲染: %r" % exc)
        return None


def main():
    age = image_age_seconds()
    if age is None:
        should_run = True
    else:
        should_run = age >= INTERVAL_MIN * 60
        print("线上图片年龄 %.1f 分钟，阈值 %d 分钟" % (age / 60.0, INTERVAL_MIN))

    print("本次%s渲染" % ("执行" if should_run else "跳过"))

    out_path = os.environ.get("GITHUB_OUTPUT")
    if out_path:
        with open(out_path, "a", encoding="utf-8") as fh:
            fh.write("run=%s\n" % ("true" if should_run else "false"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
