# Student Record Translation Notes

将中文学籍字段整理成英文 PDF 或中英对照文本，供核对译文。
在线体验版本https://coach.careerloom.app/record/
## 生成英文 PDF

1. 使用 Python 3.10 或更新版本安装依赖。

   ```bash
   python -m pip install -r requirements.txt
   ```

2. 将 `configuration.example.yaml` 复制为 `configuration.yaml`，按需填写字段。日期接受 `YYYY/MM/DD` 或 `YYYY-MM-DD`。已有原版 YAML 可以通过 `--config` 使用。

3. 在项目目录运行以下命令。默认输出到 `output/output.pdf`。可以在 YAML 中通过 `output_file_path` 指定其他路径。相对路径以配置文件所在目录为准。同名 PDF 会被替换。

   ```bash
   python main.py
   ```

常见学籍术语会自动转换。学校、姓名和专业建议填写已核实的英文值，或在 `translations` 下提供同名字段。需要在线翻译其他中文字段时，运行 `python main.py --online-translation`。此选项会把待翻译的字段值发送给 MyMemory，请使用已确认的英文值处理个人信息。

PDF 使用独立版式，沿用原版的 13 项学籍字段及 2 项来源报告日期。学信网模板、证件照片、核验二维码和验证码请在原报告中查看。正式英文报告请在[学信档案申请](https://kl.chsi.com.cn/wap/help/ckjjfa.action?id=rjkdsp06qhu6q6wo)。

## 生成中英对照纯文本

每行填写一个支持的中文字段与原值。确认过的译文可用 Tab 附在原值后。

```text
专业：计算机科学与技术
学历层次：本科
学习形式：全日制
```

```bash
python translation_notes.py input.txt notes.txt
```

此模式全程离线，遇到未收录的译法会标记为待确认。结果写入新文件。个人配置和生成的报告请留在自己的工作环境。

## License

见 `LICENSE`。日期格式化帮助函数沿用上游 Apache-2.0 代码，`format_date.py` 标明了修改。
