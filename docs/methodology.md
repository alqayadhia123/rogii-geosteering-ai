# Methodology and research boundaries | المنهجية والحدود البحثية

## Synthetic task construction | بناء المهمة الاصطناعية

The generator creates a synthetic typewell GR curve and horizontal-well trajectories. A synthetic TVT target is derived from a constructed top-elevation trend and the well Z coordinate. The pre-PS segment is exposed through `TVT_input`; post-PS values are hidden from test-well files.

ينشئ المولّد منحنى GR اصطناعياً لبئر مرجعي (Typewell) ومسارات آبار أفقية. ويُشتق هدف TVT الاصطناعي من اتجاه مُنشأ لارتفاع السطح ومن إحداثي Z للبئر. ويُتاح الجزء السابق لنقطة التنبؤ (PS) عبر `TVT_input`، بينما تُحجب قيم ما بعد PS من ملفات آبار الاختبار.

## GR matching heuristic | الطريقة الاستدلالية لمطابقة GR

The GR-matching method:

طريقة مطابقة GR:

1. obtains a `lin_top` TVT baseline;
   تحصل على خط أساس TVT من `lin_top`.
2. evaluates local candidate TVT shifts over a sliding window;
   تقيّم إزاحات TVT محلية مرشحة عبر نافذة منزلقة.
3. compares horizontal-well GR with interpolated, lightly smoothed typewell GR;
   تقارن GR للبئر الأفقي بمنحنى GR للبئر المرجعي بعد استيفائه وتنعيمه بدرجة خفيفة.
4. chooses the shift with minimum mean squared GR mismatch;
   تختار الإزاحة ذات أقل متوسط لمربع اختلاف GR.
5. median-filters the selected shifts and interpolates them along the post-PS interval.
   تطبق مرشحاً وسيطاً على الإزاحات المختارة ثم تستوفيها على امتداد الجزء اللاحق لـ PS.

Candidate shifts are restricted to the typewell TVT domain to avoid silent interpolation extrapolation. This remains a heuristic: repeated GR motifs, non-unique correlations, stratigraphic changes, and uncertainty are not fully modeled.

تُقيّد الإزاحات المرشحة بنطاق TVT للبئر المرجعي لتجنب الاستقراء الصامت أثناء الاستيفاء. وتظل هذه الطريقة استدلالية؛ إذ لا تمثل الأنماط المتكررة في GR والارتباطات غير الفريدة والتغيرات الطباقية وعدم اليقين تمثيلاً كاملاً.

## Non-claims | ما لا يدّعيه المشروع

This synthetic setup does not establish real-world geological validity, external data compatibility, or competition performance. A future real-data study requires lawful data access, documented provenance, well-level validation splits, leakage audits, and uncertainty analysis.

لا يثبت هذا الإعداد الاصطناعي الصلاحية الجيولوجية في العالم الحقيقي أو التوافق مع بيانات خارجية أو الأداء في المسابقات. وتتطلب أي دراسة مستقبلية على بيانات حقيقية وصولاً قانونياً إلى البيانات، وتوثيق مصدرها، وتقسيماً للتحقق على مستوى الآبار، وتدقيقاً لمنع تسرب البيانات، وتحليلاً لعدم اليقين.
