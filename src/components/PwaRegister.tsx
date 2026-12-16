import { useEffect, useState } from 'react'

type BeforeInstallPromptEvent = Event & {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>
}

const DISMISS_KEY = 'civicstack-install-dismissed'

function safeGet(key: string): string | null {
  try { return localStorage.getItem(key) } catch { return null }
}
function safeSet(key: string, value: string): void {
  try { localStorage.setItem(key, value) } catch {}
}

export default function PwaRegister() {
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null)
  const [showBanner, setShowBanner] = useState(false)
  const [updateReady, setUpdateReady] = useState<ServiceWorkerRegistration | null>(null)

  useEffect(() => {
    if (typeof window === 'undefined') return
    if (!('serviceWorker' in navigator)) return
    if (!import.meta.env.PROD) return

    const register = async () => {
      try {
        const reg = await navigator.serviceWorker.register('/sw.js', { scope: '/' })
        reg.addEventListener('updatefound', () => {
          const next = reg.installing
          if (!next) return
          next.addEventListener('statechange', () => {
            if (next.state === 'installed' && navigator.serviceWorker.controller) {
              setUpdateReady(reg)
            }
          })
        })
      } catch {}
    }
    register()

    let reloaded = false
    const onController = () => {
      if (reloaded) return
      reloaded = true
      window.location.reload()
    }
    navigator.serviceWorker.addEventListener('controllerchange', onController)
    return () => navigator.serviceWorker.removeEventListener('controllerchange', onController)
  }, [])

  useEffect(() => {
    if (safeGet(DISMISS_KEY)) return

    const handler = (e: Event) => {
      e.preventDefault()
      setInstallPrompt(e as BeforeInstallPromptEvent)
      setShowBanner(true)
    }
    window.addEventListener('beforeinstallprompt', handler)

    const installedHandler = () => {
      setShowBanner(false)
      setInstallPrompt(null)
    }
    window.addEventListener('appinstalled', installedHandler)

    return () => {
      window.removeEventListener('beforeinstallprompt', handler)
      window.removeEventListener('appinstalled', installedHandler)
    }
  }, [])

  const handleInstall = async () => {
    if (!installPrompt) return
    await installPrompt.prompt()
    const { outcome } = await installPrompt.userChoice
    if (outcome === 'dismissed') safeSet(DISMISS_KEY, String(Date.now()))
    setInstallPrompt(null)
    setShowBanner(false)
  }

  const handleDismiss = () => {
    setShowBanner(false)
    safeSet(DISMISS_KEY, String(Date.now()))
  }

  const handleUpdate = () => {
    const waiting = updateReady?.waiting
    if (waiting) {
      waiting.postMessage({ type: 'SKIP_WAITING' })
    } else {
      window.location.reload()
    }
  }

  return (
    <>
      {showBanner && installPrompt && (
        <div
          role="dialog"
          aria-label="Install CivicStack"
          style={{
            position: 'fixed', bottom: '1rem', left: '50%', transform: 'translateX(-50%)',
            zIndex: 9999, maxWidth: '28rem', width: 'calc(100% - 2rem)',
          }}
        >
          <div style={{
            borderRadius: '0.75rem',
            border: '1px solid rgba(37, 99, 235, 0.2)',
            background: 'rgba(255, 255, 255, 0.98)',
            backdropFilter: 'blur(12px)',
            boxShadow: '0 20px 40px -10px rgba(15, 23, 42, 0.2)',
            padding: '1rem',
            display: 'flex',
            alignItems: 'center',
            gap: '0.75rem',
          }}>
            <div style={{
              height: '2.5rem', width: '2.5rem', flexShrink: 0,
              borderRadius: '0.5rem',
              background: 'linear-gradient(135deg, #2563eb, #10b981)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>
              </svg>
            </div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ fontSize: '0.875rem', fontWeight: 600, color: '#0f172a' }}>Install CivicStack</div>
              <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Faster launch, offline access, home-screen icon.</div>
            </div>
            <button
              onClick={handleDismiss}
              style={{
                fontSize: '0.75rem', padding: '0.4rem 0.75rem',
                borderRadius: '0.375rem', color: '#64748b',
                background: 'transparent', border: 0, cursor: 'pointer',
              }}
            >
              Not now
            </button>
            <button
              onClick={handleInstall}
              style={{
                fontSize: '0.75rem', fontWeight: 600,
                padding: '0.4rem 0.9rem', borderRadius: '0.375rem',
                background: '#2563eb', color: '#fff',
                border: 0, cursor: 'pointer',
              }}
            >
              Install
            </button>
          </div>
        </div>
      )}

      {updateReady && (
        <div
          role="status"
          aria-label="Update available"
          style={{
            position: 'fixed', bottom: '1rem', right: '1rem',
            zIndex: 9999, maxWidth: '24rem',
          }}
        >
          <div style={{
            borderRadius: '0.75rem',
            border: '1px solid rgba(16, 185, 129, 0.25)',
            background: 'rgba(255, 255, 255, 0.98)',
            backdropFilter: 'blur(12px)',
            boxShadow: '0 20px 40px -10px rgba(15, 23, 42, 0.2)',
            padding: '0.75rem',
            display: 'flex', alignItems: 'center', gap: '0.75rem',
          }}>
            <div style={{ fontSize: '0.75rem', color: '#0f172a' }}>New version available</div>
            <button
              onClick={handleUpdate}
              style={{
                fontSize: '0.75rem', fontWeight: 600,
                padding: '0.3rem 0.7rem', borderRadius: '0.375rem',
                background: '#10b981', color: '#fff',
                border: 0, cursor: 'pointer',
              }}
            >
              Reload
            </button>
          </div>
        </div>
      )}
    </>
  )
}
