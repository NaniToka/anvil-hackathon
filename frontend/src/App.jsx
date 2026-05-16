import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Sparkles, Send, FileText, CheckCircle2, Search, Cpu, Mail } from 'lucide-react';

const SAMPLE_TICKET = `SUPPORT TICKET #4821
Customer  : Acme Corp (Enterprise Plan)
Priority  : P1 — Production Down
Component : Authentication Service

Description:
After upgrading our Python backend from 3.11 to 3.13, all API requests that go through our OAuth2 middleware are returning HTTP 500.

Traceback:
TypeError: decode() got an unexpected keyword argument 'algorithms' in auth/middleware.py line 42.

Environment: Python 3.13.1, PyJWT 1.7.1, Flask 3.1.0.`;

function App() {
  const [ticket, setTicket] = useState('');
  const [result, setResult] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const analyzeTicket = async () => {
    if (!ticket.trim()) return;
    
    setLoading(true);
    setError(null);
    setResult('');

    try {
      const response = await fetch('http://localhost:8000/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: ticket }),
      });

      if (!response.ok) {
        throw new Error('Pipeline execution failed. Check backend logs.');
      }

      const data = await response.json();
      setResult(data.result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const loadSample = () => setTicket(SAMPLE_TICKET);

  return (
    <div className="app-container">
      <header>
        <div className="logo">
          <div className="logo-icon">
            <Sparkles size={18} fill="white" />
          </div>
          <span>Ascent AI</span>
        </div>
        <div className="status-badge" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.75rem', color: '#10b981' }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#10b981' }}></div>
          Backend Online (Port 8000)
        </div>
      </header>

      <main>
        {/* Left Panel: Input */}
        <section className="panel">
          <div className="panel-header">
            <FileText size={16} color="#3b82f6" />
            <h2 className="panel-title">Support Ticket Input</h2>
          </div>
          <div className="editor-container">
            <textarea
              placeholder="Paste the customer support ticket here..."
              value={ticket}
              onChange={(e) => setTicket(e.target.value)}
            />
          </div>
          <div className="actions" style={{ gap: '1rem' }}>
            <button className="btn-secondary" onClick={loadSample} style={{ background: 'transparent', border: '1px solid var(--border-color)', color: 'var(--text-secondary)', padding: '0.75rem 1rem', borderRadius: '12px', cursor: 'pointer' }}>
              Load Sample
            </button>
            <button 
              className="btn-primary" 
              onClick={analyzeTicket} 
              disabled={loading || !ticket.trim()}
            >
              {loading ? 'Processing...' : (
                <>
                  <Send size={16} />
                  Run Pipeline
                </>
              )}
            </button>
          </div>
        </section>

        {/* Right Panel: Results */}
        <section className="panel">
          <div className="panel-header" style={{ justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <CheckCircle2 size={16} color="#8b5cf6" />
              <h2 className="panel-title">Autonomous Result</h2>
            </div>
          </div>
          <div className="results-container">
            {loading ? (
              <div className="loading-overlay">
                <div className="spinner"></div>
                <div style={{ textAlign: 'center' }}>
                  <p style={{ fontWeight: 600, color: 'white', marginBottom: '0.5rem' }}>Agents are Working</p>
                  <div style={{ display: 'flex', gap: '1rem', opacity: 0.7, fontSize: '0.8rem' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}><Search size={12}/> Researching</span>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}><Cpu size={12}/> Analyzing</span>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}><Mail size={12}/> Drafting</span>
                  </div>
                </div>
              </div>
            ) : result ? (
              <div className="markdown-content">
                <ReactMarkdown>{result}</ReactMarkdown>
              </div>
            ) : error ? (
              <div className="empty-state" style={{ color: '#ef4444', opacity: 1 }}>
                <p>Error: {error}</p>
              </div>
            ) : (
              <div className="empty-state">
                <Sparkles size={48} style={{ marginBottom: '1rem' }} />
                <p>Enter a ticket and run the pipeline to see AI analysis.</p>
              </div>
            )}
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
