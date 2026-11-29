export default function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="site-footer-in">
        <div>
          <strong>بيّنة</strong>
          <p>تحليل عقود الخدمات للعاملين المستقلين والمنشآت الصغيرة.</p>
        </div>
        <nav aria-label="روابط سريعة">
          <a href="#/">الرئيسية</a>
          <a href="#/analyze">حلّل عقدك</a>
          <a href="#/about">عن بيّنة</a>
        </nav>
        <p className="site-footer-note">بيّنة أداة مساعدة لفهم العقد ولا تغني عن الاستشارة القانونية.</p>
      </div>
    </footer>
  )
}
