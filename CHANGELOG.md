# Changelog | سجل التغييرات

All notable project changes will be documented here. This file records repository changes; it does not certify model performance.

سيُوثّق هنا كل تغيير مهم في المشروع. يسجل هذا الملف تغييرات المستودع، ولا يُعد تصديقاً على أداء النماذج.

## [Unreleased] | قيد التطوير

### Added | إضافات

- Bilingual English/Arabic README and research documentation.
- Synthetic dataset generator, structural checks, baseline methods, GR matching, particle-filter experiments, and well-grouped validation.
- GitHub Actions test matrix for Python 3.10, 3.11, and 3.12 (pending merge of the CI hardening pull request).
- Citation metadata in `CITATION.cff`.\n- Installable `geosteering` package APIs for Baseline, GR Matching, and Particle Filter; legacy example import paths retained.

- ملف README ووثائق بحثية باللغتين الإنجليزية والعربية.
- مولّد بيانات اصطناعية، وفحوص بنيوية، وطرق أساسية، ومطابقة GR، وتجارب مرشح الجسيمات، وتحقق مجمّع حسب البئر.
- مصفوفة اختبارات GitHub Actions لإصدارات Python 3.10 و3.11 و3.12 (بانتظار دمج طلب تحسين CI).
- بيانات الاستشهاد في `CITATION.cff`.\n- واجهات حزمة `geosteering` القابلة للتثبيت لنماذج Baseline وGR Matching وParticle Filter، مع الحفاظ على مسارات الاستيراد القديمة في مجلد الأمثلة.

### Evidence and limitations | الأدلة والقيود

- Historical synthetic RMSE figures remain user-reported and independently unverified.
- Real-well validation, geological generalization, and external competition compatibility are not established.
- Local truth files and private/competition data must not be committed or included in release assets.

- تظل أرقام RMSE الاصطناعية التاريخية مقدمة من المستخدم وغير متحقق منها بصورة مستقلة.
- لم يثبت التحقق على آبار حقيقية أو التعميم الجيولوجي أو التوافق مع مسابقات خارجية.
- يجب عدم رفع ملفات الحقيقة المحلية أو البيانات الخاصة/بيانات المسابقات إلى المستودع أو تضمينها في ملفات الإصدار.
