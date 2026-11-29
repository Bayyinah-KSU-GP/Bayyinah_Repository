const FEATURES = [
  'رفع ملف العقد أو إدخال نصه مباشرة.',
  'استخراج المعلومات الأساسية والتعريف بأطراف العقد.',
  'تصنيف بنود العقد حسب موضوعاتها، مثل الدفع ونطاق العمل وإنهاء العقد والمسؤولية.',
  'رصد المخاطر المحتملة والتنبيهات مع توضيح أدلتها.',
  'رصد مواضع الغموض في بنود العقد وتحديد أنواعها.',
  'كشف المعلومات الناقصة والفراغات غير المعبأة والفئات المهمة التي لم يتناولها العقد.',
  'تقديم شرح مبسط للبنود مع عرض نصوصها الأصلية وتظليلها داخل ملف العقد عند التحقق من تطابقها.',
  'إتاحة تحميل تقرير بنتائج التحليل.',
]
const LIMITS = [
  'تختص بيّنة بتحليل عقود الخدمات المكتوبة باللغة العربية.',
  'تقدم المنصة تحليلًا مساعدًا لفهم العقود، ولا تُعد بديلًا عن الاستشارة القانونية المتخصصة.',
  'تعتمد دقة النتائج على وضوح محتوى العقد وجودة النص المستخرج منه.',
]
const LATER = [
  'الحسابات الشخصية: إتاحة حساب خاص لكل مستخدم للوصول إلى خدمات المنصة.',
  'الاستفسار عن العقد: الإجابة عن الاستفسارات المتعلقة بمحتوى العقد، بالاستناد إلى بنوده والمراجع النظامية السعودية ذات الصلة.',
  'مقارنة العقود: عرض البنود المتقابلة وإبراز أوجه التشابه والاختلاف بينها، مع تقديم ملخص لنتائج المقارنة.',
]
const TEAM = ['Noor Alghuwairy', 'Afnan Al-Shulayyil', 'Albatool Aljaber', 'Rana Alsalman']

export default function About() {
  return (
    <div className="page-narrow about">
      <header className="about-head">
        <h1>وضوح أكثر، قبل القرار.</h1>
        <p>بيّنة منصة مدعومة بالذكاء الاصطناعي تساعد العاملين المستقلين والمنشآت الصغيرة في السعودية على فهم عقود الخدمات ومراجعة بنودها قبل التوقيع.</p>
      </header>

      <section className="about-block card">
        <h2>ما الذي تقدمه بيّنة؟</h2>
        <ul className="about-list">{FEATURES.map((f) => <li key={f}>{f}</li>)}</ul>
      </section>

      <div className="about-two">
        <section className="about-block card">
          <h2>نطاق الاستخدام</h2>
          <ul className="about-list">{LIMITS.map((f) => <li key={f}>{f}</li>)}</ul>
        </section>
        <section className="about-block card">
          <h2>الخصوصية</h2>
          <p>تؤمن بيّنة بأهمية الحفاظ على خصوصية المستخدمين وسرية مستنداتهم، وتحرص على التعامل مع محتوى العقود بمسؤولية، بما يقتصر على الأغراض اللازمة للتحليل وتقديم النتائج، مع مراعاة حساسية المعلومات والبيانات الواردة فيها.</p>
        </section>
      </div>

      <section className="about-block card about-later" aria-labelledby="later-heading">
        <h2 id="later-heading">قادم في الإصدار الثاني</h2>
        <ul className="about-list">{LATER.map((f) => <li key={f}>{f}</li>)}</ul>
      </section>

      <section className="about-team-panel" aria-labelledby="team-heading">
        <div className="team-intro">
          <h2 id="team-heading">فريق بيّنة</h2>
        </div>
        <div className="team-supervisor">
          <span className="team-eyebrow">الإشراف الأكاديمي</span>
          <strong dir="ltr">Prof. Heyam AlBaity</strong>
        </div>
        <div className="team-members" aria-label="أعضاء فريق بيّنة">
          {TEAM.map((name) => <div className="team-member" key={name}>
            <span dir="ltr">{name}</span>
          </div>)}
        </div>
      </section>

      <div className="about-cta"><a className="landing-cta" href="#/analyze">ابدأ تحليل عقدك <span aria-hidden="true">←</span></a></div>
    </div>
  )
}
