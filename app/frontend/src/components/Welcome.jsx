const FEATURES = [
  { title: 'البنود والفئات', body: 'كل بند في العقد مع فئته، مثل الدفع ونطاق العمل وإنهاء العقد.' },
  { title: 'المعلومات ومخاطرها', body: 'المعلومات المهمة في كل فئة، والمخاطر مع النص اللي يثبتها من العقد.' },
  { title: 'الفراغات والنواقص', body: 'الحقول اللي ما تعبّت، والفئات المهمة اللي ما لقيناها.' },
]

export default function Welcome({ offline }) {
  return (
    <section className="welcome">
      <img src="/logo.png" alt="" aria-hidden="true" className="welcome-logo" />
      <div className="welcome-text">
        <h1>افهم عقدك قبل ما توقّع</h1>
        <p>
          أرفق عقد الخدمات أو الصق نصه، ونقسّمه لك إلى بنود ونبيّن فئة كل بند، ونستخرج المعلومات المهمة ومخاطرها،
          ونوضح الفراغات اللي ما تعبّت.
        </p>
      </div>
      <div className="features">
        {FEATURES.map((f) => (
          <div key={f.title} className="feature">
            <span className="feature-title">{f.title}</span>
            <span className="feature-body">{f.body}</span>
          </div>
        ))}
      </div>
      {offline && (
        <div className="notice notice-risk" role="status">
          خادم بيّنة غير متصل حاليًا. شغّل الخادم من مجلد app/backend ثم حدّث الصفحة.
        </div>
      )}
    </section>
  )
}
