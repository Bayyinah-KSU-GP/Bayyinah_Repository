import { Alert } from './Icons.jsx'

export default function ErrorCard({ error }) {
  return (
    <div className="notice notice-risk error-card" role="alert">
      <Alert />
      <div>
        <div className="notice-title">ما قدرنا نحلل العقد</div>
        <div>{error.message}</div>
      </div>
    </div>
  )
}
