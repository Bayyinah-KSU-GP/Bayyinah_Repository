import { Plus } from './Icons.jsx'

const LINKS = [['/', 'الرئيسية'], ['/analyze', 'حلّل عقدك'], ['/about', 'عن بيّنة']]

/** state: 'busy' while an analysis runs, 'ready' when its result waits on the analysis page, else null. */
export default function SiteHeader({ route, state, canReset, onNew }) {
  return (
    <header className="topbar">
      <div className="topbar-in">
        <a className="brand" href="#/" aria-label="بيّنة، الصفحة الرئيسية">
          <img src="/logo.png" alt="" className="brand-logo" />
        </a>
        <nav className="site-nav" aria-label="التنقل الرئيسي">
          {LINKS.map(([path, label]) => (
            <a key={path} href={`#${path}`} className={`nav-link ${route === path ? 'active' : ''}`} aria-current={route === path ? 'page' : undefined}>
              {label}
              {path === '/analyze' && state === 'busy' && <span className="nav-dot busy" role="img" aria-label="جارٍ التحليل" />}
              {path === '/analyze' && state === 'ready' && <span className="nav-dot ready" role="img" aria-label="النتيجة جاهزة" />}
            </a>
          ))}
        </nav>
        <div className="topbar-side">
          {canReset && <button type="button" className="btn-primary" onClick={onNew}><Plus /> تحليل جديد</button>}
        </div>
      </div>
    </header>
  )
}
