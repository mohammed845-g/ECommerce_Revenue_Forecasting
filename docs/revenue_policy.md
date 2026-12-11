# Revenue Recognition Policy (v1.0)

**Status:** Draft للاعتماد | **Phase:** 5.0 | **مبني على:** نتائج EDA (Phase 4) على `Final_Data`

## 1. التعريفات

| المصطلح | التعريف |
| --- | --- |
| **Gross Sales** | مجموع `sale_price` لكل الـItems (كل الـStatuses) |
| **Cancelled Sales** | مجموع `sale_price` للـItems بحالة `Cancelled` |
| **Returned Sales** | مجموع `sale_price` للـItems بحالة `Returned` |
| **Net Revenue** | Gross Sales − Cancelled Sales − Returned Sales |
| **COGS** | مجموع `unit_cost` لنفس الـItems المحسوبة في Net Revenue |
| **Gross Profit** | Net Revenue − COGS |

> عمود `revenue` الموجود في `cleaned_financial_transactions.csv` يساوي `sale_price` في كل الصفوف، يعني هو Gross Sales وليس Net Revenue. ممنوع استخدامه كـTarget.

## 2. القرارات

### 2.1 Date Basis = Created Date
- كل Item يتنسب لشهر `created_at`.
- **المبرر:** `delivered_at` موجود لـ29.5% فقط من الـItems (حالة Complete بس)، فاستخدامه هيحذف أغلب الإيراد. و12.6% من الـDelivered بتعدّي حدود الشهر.

### 2.2 Cancelled
- مستبعدة بالكامل من Net Revenue، ومتنسبة لشهر الإنشاء (مفيش تاريخ إلغاء في الداتا).

### 2.3 Returned = تُخصم في شهر الإنشاء الأصلي (Cohort Basis)
- **المبرر:**
  - الـTarget بيتحسب على نفس الأساس الزمني للبيع، فمفيش Net Revenue سالب أو متأخر.
  - 448 Item Returned من غير `returned_at`، وأساس شهر الإنشاء بيشملهم بدون تخمين.
  - فرق الأساسين صغير: متوسط 1.1% وأقصى 7.4% شهريًا (مقاسة على الشهور الصالحة).
  - زمن الإرجاع Median 5.4 يوم وP95 8.5 يوم، وآخر تاريخ في الداتا 2024-01-21، فشهر 2023-12 مكتمل الإرجاعات تقريبًا (182 Item بس اتأرّخوا في يناير 2024).
- **للمرجع:** نعرض جدول Returns حسب شهر الإرجاع (Return-month Basis) في Phase 5 كـReference فقط.

### 2.4 Processing وShipped = يُحسبون ضمن Net Revenue
- هما 50.9% من قيمة الـGross، وحالتهم عمرها ما بتتحوّل لـComplete حتى في الشهور القديمة (النسبة ثابتة 51.5% عبر كل الشهور).
- استبعادهم هيقلّل الإيراد للنص بدون أي مبرر محاسبي، وده Assumption موثق في `assumptions.md`.
- **المخاطرة:** لو الداتا الحقيقية فيها Processing لسه ما اتحقق، الأرقام مبالغ فيها. بما إن Dataset Synthetic، ده مقبول مع التوثيق.

### 2.5 الصفوف بدون `created_at`
- 4,405 Item (3.0% من الـItems، **$267,749 = 3.07% من Gross Sales**).
- مستبعدة من السلاسل الزمنية والـModeling، ومحتفظ بيها في تحليلات غير زمنية (Category وBrand...).
- الفرق يظهر صراحة في جدول الـReconciliation.

### 2.6 النطاق الزمني للـModeling
- من **2019-02** لـ**2023-12** (59 شهر كامل). شهر 2019-01 و2024-01 جزئيان ومستبعدان.

## 3. Reconciliation (الأرقام الفعلية)

| البند | القيمة ($) |
| --- | --- |
| Gross Sales الكلي (كل الصفوف) | 8,730,907 |
| (−) صفوف بدون created_at | 267,749 |
| = Gross Sales المؤرّخ | 8,463,158 |
| (−) Cancelled | 1,563,122 |
| (−) Returned | 740,793 |
| = **Net Revenue المؤرّخ** | **6,159,244** (72.8% من الـGross المؤرّخ) |
| منه: الشهور الصالحة للـModeling فقط | Gross 8,028,224 → **Net 5,841,907** |

Gross Margin على الـItems المحسوبة في Net Revenue = 51.9%.

## 4. Target المعتمد للـML
**Monthly Net Revenue** حسب 2.1 إلى 2.4، على الشهور الصالحة فقط. يُعرض Gross Sales كـReference.

## 5. نقاط تحتاج اعتماد صريح
1. Processing وShipped ضمن Net Revenue (2.4).
2. Cohort Basis للمرتجعات (2.3).
3. استبعاد الـ3.07% بدون تاريخ (2.5).

## 6. Change Log
| التاريخ | التغيير |
| --- | --- |
| 2026-12-11 | v1.0 مسودة أولية من نتائج EDA |
