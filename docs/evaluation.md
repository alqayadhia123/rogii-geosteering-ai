# Evaluation protocol | بروتوكول التقييم

Predictions are generated without access to `test_truth.csv`. The truth file is used only by the separate local evaluator after prediction.

تُنشأ التنبؤات دون إتاحة الملف `test_truth.csv` للنموذج. ولا يُستخدم ملف الحقيقة إلا بواسطة أداة التقييم المحلية المنفصلة بعد إنشاء التنبؤات.

```bash
python examples/baseline.py --data data/ --method lin_top --out submission_baseline.csv
python examples/gr_match.py --data data/ --out submission_gr.csv
python examples/evaluate.py --pred submission_baseline.csv --truth data/test_truth.csv
python examples/evaluate.py --pred submission_gr.csv --truth data/test_truth.csv
```

The evaluator validates required columns, unique/non-null IDs, finite numeric values, and one-to-one matching. It reports overall and per-well RMSE. Extra prediction IDs are reported as a warning; missing truth IDs are a hard error.

تتحقق أداة التقييم من الأعمدة المطلوبة، ومن أن المعرّفات فريدة وغير فارغة، ومن أن القيم الرقمية منتهية، ومن وجود مطابقة واحد إلى واحد. وتعرض RMSE الإجمالي وRMSE لكل بئر. تُعرض معرّفات التنبؤ الزائدة على شكل تحذير، أما معرّفات الحقيقة المفقودة فتُعد خطأً مانعاً.

Report each experiment with generator parameters, random seeds, model settings, code revision, prediction file hash, and evaluation output. Never publish local truth data.

وثّق كل تجربة مع معاملات المولّد والبذور العشوائية وإعدادات النموذج وإصدار الشيفرة وبصمة ملف التنبؤ ومخرجات التقييم. لا تنشر بيانات الحقيقة المحلية مطلقاً.
