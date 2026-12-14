
import { useEffect, useState, type FormEvent } from 'react'
import './App.css'

type View = 'Dashboard' | 'Ask NEXUS' | 'Knowledge Base' | 'Services'

type BackendStatus = 'checking' | 'online' | 'offline'

interface QueryResponse {
  question: string
  answer: string
  status: string
}

function App() {
  const [activeView, setActiveView] = useState<View>('Dashboard')
  const [backendStatus, setBackendStatus] =
    useState<BackendStatus>('checking')

  const [question, setQuestion] = useState('')
  const [response, setResponse] = useState<QueryResponse | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')

  // Check whether the FastAPI backend is running.
  useEffect(() => {
    async function checkBackend() {
      try {
        const result = await fetch('/api/v1/health')

        if (!result.ok) {
          throw new Error('Backend health check failed')
        }

        setBackendStatus('online')
      } catch {
        setBackendStatus('offline')
      }
    }

    checkBackend()
  }, [])

  // Send an engineering question to the backend.
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (question.trim().length < 3) {
      setError('Please enter a question with at least 3 characters.')
      return
    }

    setIsLoading(true)
    setError('')
    setResponse(null)

    try {
      const result = await fetch('/api/v1/query', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          question: question.trim(),
        }),
      })

      if (!result.ok) {
        throw new Error('Unable to process your question.')
      }

      const data: QueryResponse = await result.json()
      setResponse(data)
    } catch {
      setError(
        'Could not connect to NEXUS. Make sure the backend is running.'
      )
    } finally {
      setIsLoading(false)
    }
  }

  const navigation: { name: View; icon: string }[] = [
    { name: 'Dashboard', icon: '◫' },
    { name: 'Ask NEXUS', icon: '✳' },
    { name: 'Knowledge Base', icon: '▤' },
    { name: 'Services', icon: '◇' },
  ]

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">N</div>
          <div>
            <h1>NEXUS</h1>
            <span>ENGINEERING INTELLIGENCE</span>
          </div>
        </div>

        <div className="nav-section">
          <p className="nav-label">WORKSPACE</p>

          {navigation.map((item) => (
            <button
              key={item.name}
              className={`nav-item ${
                activeView === item.name ? 'active' : ''
              }`}
              onClick={() => setActiveView(item.name)}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.name}
            </button>
          ))}
        </div>

        <div className="sidebar-bottom">
          <div className="connection-card">
            <div className="connection-heading">
              <span
                className={`status-dot ${backendStatus}`}
              />
              <span>Backend connection</span>
            </div>

            <strong>
              {backendStatus === 'online'
                ? 'Connected'
                : backendStatus === 'offline'
                  ? 'Disconnected'
                  : 'Checking...'}
            </strong>

            <span className="connection-url">
              localhost:8000
            </span>
          </div>

          <div className="sidebar-footer">
            <span> NEXUS </span>
            <span> v0.1.0 </span>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span> {activeView}
          </div>

          <div className="topbar-right">
            <span className="environment">
              <span className="status-dot online" />
              DEVELOPMENT
            </span>
            <div className="user-avatar">U</div>
          </div>
        </header>

        <div className="page-content">
          {activeView === 'Dashboard' && (
            <section>
              <div className="page-heading">
                <div>
                  <p className="eyebrow">ENGINEERING WORKSPACE</p>
                  <h2>Welcome to NEXUS.</h2>
                  <p className="page-description">
                    Your engineering intelligence workspace.
                    Understand your systems, explore dependencies,
                    and investigate technical changes.
                  </p>
                </div>

                <button
                  className="primary-button"
                  onClick={() => setActiveView('Ask NEXUS')}
                >
                  <span>✳</span> Ask NEXUS
                </button>
              </div>

              <div className="stats-grid">
                <div className="stat-card">
                  <div className="stat-top">
                    <span>Knowledge Sources</span>
                    <span className="stat-icon">▤</span>
                  </div>
                  <h3>0</h3>
                  <p>Documents indexed</p>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <span>Microservices</span>
                    <span className="stat-icon">◇</span>
                  </div>
                  <h3>4</h3>
                  <p>Planned system services</p>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <span>Queries</span>
                    <span className="stat-icon">✳</span>
                  </div>
                  <h3>0</h3>
                  <p>AI retrieval not enabled</p>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <span>Backend</span>
                    <span className="stat-icon">⌁</span>
                  </div>
                  <h3 className="status-value">
                    {backendStatus === 'online'
                      ? 'Online'
                      : backendStatus === 'offline'
                        ? 'Offline'
                        : 'Checking'}
                  </h3>
                  <p>FastAPI connection</p>
                </div>
              </div>

              <div className="content-grid">
                <div className="panel system-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>System overview</h3>
                      <p>Your engineering environment</p>
                    </div>
                    <span className="live-label">LIVE STATUS</span>
                  </div>

                  <div className="service-row">
                    <div className="service-symbol">A</div>
                    <div className="service-details">
                      <strong>Authentication Service</strong>
                      <span>Identity and access management</span>
                    </div>
                    <span className="planned-badge">Planned</span>
                  </div>

                  <div className="service-row">
                    <div className="service-symbol">P</div>
                    <div className="service-details">
                      <strong>Payment Service</strong>
                      <span>Payment processing</span>
                    </div>
                    <span className="planned-badge">Planned</span>
                  </div>

                  <div className="service-row">
                    <div className="service-symbol">O</div>
                    <div className="service-details">
                      <strong>Order Service</strong>
                      <span>Order management</span>
                    </div>
                    <span className="planned-badge">Planned</span>
                  </div>

                  <div className="service-row">
                    <div className="service-symbol">S</div>
                    <div className="service-details">
                      <strong>Shipping Service</strong>
                      <span>Delivery and shipment tracking</span>
                    </div>
                    <span className="planned-badge">Planned</span>
                  </div>
                </div>

                <div className="panel quick-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Quick actions</h3>
                      <p>Explore NEXUS</p>
                    </div>
                  </div>

                  <button
                    className="quick-action"
                    onClick={() => setActiveView('Ask NEXUS')}
                  >
                    <span className="quick-icon">✳</span>
                    <span>
                      <strong>Ask an engineering question</strong>
                      <small>Investigate your technical systems</small>
                    </span>
                    <span className="arrow">→</span>
                  </button>

                  <button
                    className="quick-action"
                    onClick={() => setActiveView('Knowledge Base')}
                  >
                    <span className="quick-icon">▤</span>
                    <span>
                      <strong>Explore knowledge base</strong>
                      <small>Manage engineering knowledge</small>
                    </span>
                    <span className="arrow">→</span>
                  </button>

                  <button
                    className="quick-action"
                    onClick={() => setActiveView('Services')}
                  >
                    <span className="quick-icon">◇</span>
                    <span>
                      <strong>View microservices</strong>
                      <small>Explore service architecture</small>
                    </span>
                    <span className="arrow">→</span>
                  </button>
                </div>
              </div>

              <div className="bottom-note">
                <span>✳</span>
                <div>
                  <strong>NEXUS is under active development.</strong>
                  <p>
                    AI-powered retrieval, document ingestion, and
                    dependency intelligence are coming in future stages.
                  </p>
                </div>
              </div>
            </section>
          )}

          {activeView === 'Ask NEXUS' && (
            <section>
              <div className="page-heading">
                <div>
                  <p className="eyebrow">ENGINEERING INTELLIGENCE</p>
                  <h2>Ask NEXUS.</h2>
                  <p className="page-description">
                    Ask questions about your architecture, APIs,
                    services, and technical documentation.
                  </p>
                </div>
              </div>

              <div className="ask-container">
                <div className="ask-intro">
                  <div className="ask-logo">✳</div>
                  <h3>What do you want to investigate?</h3>
                  <p>
                    Submit an engineering question to the NEXUS backend.
                  </p>
                </div>

                <form onSubmit={handleSubmit} className="question-form">
                  <textarea
                    value={question}
                    onChange={(event) => setQuestion(event.target.value)}
                    placeholder="e.g. Does the latest authentication API change affect our payment service?"
                    rows={4}
                  />

                  <div className="form-bottom">
                    <span>Minimum 3 characters</span>
                    <button
                      type="submit"
                      className="primary-button"
                      disabled={isLoading}
                    >
                      {isLoading ? 'Processing...' : 'Submit question →'}
                    </button>
                  </div>
                </form>

                {error && (
                  <div className="error-message">{error}</div>
                )}

                {response && (
                  <div className="response-panel">
                    <div className="response-header">
                      <span className="response-symbol">✳</span>
                      <div>
                        <strong>NEXUS response</strong>
                        <small>Backend response received</small>
                      </div>
                      <span className="received-badge">
                        {response.status}
                      </span>
                    </div>

                    <div className="response-body">
                      <p className="response-label">YOUR QUESTION</p>
                      <p>{response.question}</p>

                      <p className="response-label">RESPONSE</p>
                      <p>{response.answer}</p>
                    </div>
                  </div>
                )}

                <div className="example-questions">
                  <p>EXAMPLE QUESTIONS</p>
                  <button
                    onClick={() =>
                      setQuestion(
                        'Does the authentication API change affect our payment service?'
                      )
                    }
                  >
                    Does an authentication API change affect payments?
                  </button>
                  <button
                    onClick={() =>
                      setQuestion(
                        'What dependencies exist between our microservices?'
                      )
                    }
                  >
                    What dependencies exist between our microservices?
                  </button>
                </div>
              </div>
            </section>
          )}

          {activeView === 'Knowledge Base' && (
            <section className="placeholder-page">
              <div className="placeholder-icon">▤</div>
              <p className="eyebrow">KNOWLEDGE MANAGEMENT</p>
              <h2>Knowledge Base</h2>
              <p>
                This is where we'll upload and manage technical
                documents, API specifications, source code, and
                architecture information.
              </p>
              <span className="coming-soon">INGESTION ENGINE NOT IMPLEMENTED</span>
            </section>
          )}

          {activeView === 'Services' && (
            <section className="placeholder-page">
              <div className="placeholder-icon">◇</div>
              <p className="eyebrow">SYSTEM ARCHITECTURE</p>
              <h2>Microservices</h2>
              <p>
                This area will eventually show service relationships,
                dependencies, API connections, and version changes.
              </p>
              <span className="coming-soon">SERVICE GRAPH NOT IMPLEMENTED</span>
            </section>
          )}
        </div>
      </main>
    </div>
  )
}

export default App
