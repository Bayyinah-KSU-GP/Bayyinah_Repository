import { Plus } from './Icons.jsx'

export default function Header({ onNew, showNew }) {
  return (
    <header className="topbar">
      <div className="topbar-in">
        <div className="brand">
          <img src="/logo.png" alt="بيّنة" className="brand-logo" />
          <span className="brand-tag">تحليل عقود الخدمات للعاملين المستقلين</span>
        </div>
        {showNew && (
          <button type="button" className="btn-primary" onClick={onNew}>
            <Plus /> تحليل جديد
          </button>
        )}
      </div>
    </header>
  )
}
