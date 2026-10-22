import { useEffect, useRef, useState } from 'react'
import { analyze, health } from './lib/api.js'
import Composer from './components/Composer.jsx'
import ErrorCard from './components/ErrorCard.jsx'
import Header from './components/Header.jsx'
import LoadingCard from './components/LoadingCard.jsx'
import Result from './components/Result.jsx'
import UserMessage from './components/UserMessage.jsx'
import Welcome from './components/Welcome.jsx'

let nextId = 1

export default function App() {
  // Conversation: a user message (file or pasted text) followed by the assistant reply.
  const [messages, setMessages] = useState([])
  const [offline, setOffline] = useState(false)
  const lastReply = useRef(null)
  const busy = messages.some((m) => m.role === 'assistant' && m.status === 'loading')

  useEffect(() => {
    health().then((h) => setOffline(h === null))
  }, [])

  useEffect(() => {
    lastReply.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [messages.length])

  async function send(input) {
    const user = input.file
      ? { id: nextId++, role: 'user', kind: 'file', format: 'PDF', name: input.file.name, size: input.file.size }
      : input.fileName
      ? { id: nextId++, role: 'user', kind: 'file', format: input.format, name: input.fileName, size: input.fileSize }
      : { id: nextId++, role: 'user', kind: 'text', length: input.text.length, preview: input.text.trim().slice(0, 220) + (input.text.trim().length > 220 ? '…' : '') }
    const replyId = nextId++
    const startedAt = Date.now()
    setMessages((m) => [...m, user, { id: replyId, role: 'assistant', status: 'loading', startedAt }])

    const update = (patch) => setMessages((m) => m.map((x) => (x.id === replyId ? { ...x, ...patch } : x)))
    try {
      const contract = await analyze(input)
      setOffline(false)
      update({ status: 'done', contract, elapsed: Date.now() - startedAt })
    } catch (error) {
      if (error.code === 'network') setOffline(true)
      update({ status: 'error', error })
    }
  }

  const last = messages.filter((m) => m.role === 'assistant').at(-1)

  return (
    <div className="app">
      <Header showNew={messages.length > 0 && !busy} onNew={() => setMessages([])} />
      <main className={messages.length ? 'thread' : 'thread empty'}>
        {messages.length === 0 && <Welcome offline={offline} />}
        {messages.map((m) =>
          m.role === 'user' ? (
            <UserMessage key={m.id} msg={m} />
          ) : (
            <div key={m.id} className="row-assistant" ref={m === last ? lastReply : undefined}>
              <div className="avatar" aria-hidden="true">ب</div>
              <div className="assistant-body">
                {m.status === 'loading' && <LoadingCard startedAt={m.startedAt} />}
                {m.status === 'error' && <ErrorCard error={m.error} />}
                {m.status === 'done' && <Result contract={m.contract} elapsed={m.elapsed} />}
              </div>
            </div>
          ),
        )}
      </main>
      <Composer onSend={send} busy={busy} />
    </div>
  )
}
