# MCQQBot3

## How to start

1. generate project using `nb create` .
2. install plugins using `nb plugin install` .
3. run your bot using `nb run` .

## Documentation

See [Docs](https://nonebot.dev/)

https://github.com/17TheWord/nonebot-plugin-mcqq/wiki/2.-nonebot%E7%AB%AF%E9%85%8D%E7%BD%AE%E6%96%87%E4%BB%B6

## 注意

nb docker generate 生成的 Dockerfile 可能不会安装所有pip依赖，所以需要在里面多一行 RUN pip install --no-cache-dir -e . 安装完全套依赖才可以正常工作。