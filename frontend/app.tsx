const { useState, useEffect, useRef } = React;

const API_BASE = '/api/v1';

// Preset Example Queries requested by user prompt
const PRESET_QUERIES = [
  "I forgot my password.",
  "Password is incorrect.",
  "How do I check my leave balance?",
  "My VPN connection keeps dropping.",
  "Where can I view my monthly invoice?",
  "What is the secret recipe for quantum coffee?"
];

function App() {
  // Main State
  const [ticketQuery, setTicketQuery] = useState('');
  const [classificationResult, setClassificationResult] = useState(null);
  const [ticketHistory, setTicketHistory] = useState([]);
  const [faqs, setFaqs] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [isLoading, setIsLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  
  // Modals State
  const [isAdminOpen, setIsAdminOpen] = useState(false);
  const [isAnalyticsOpen, setIsAnalyticsOpen] = useState(false);
  const [analyticsData, setAnalyticsData] = useState(null);
  const [clusterData, setClusterData] = useState(null);
  const [isClusteringLoading, setIsClusteringLoading] = useState(false);

  // Admin FAQ Form State
  const [editingFaq, setEditingFaq] = useState(null); // null for add, object for edit
  const [faqForm, setFaqForm] = useState({ category: '', question: '', answer: '' });
  const [adminMsg, setAdminMsg] = useState('');

  const chartRef = useRef(null);
  const chartInstance = useRef(null);

  // Load Initial Data
  useEffect(() => {
    fetchFaqs();
    fetchHistory();
  }, []);

  // Fetch FAQs
  const fetchFaqs = async () => {
    try {
      const res = await fetch(`${API_BASE}/faqs`);
      if (res.ok) {
        const data = await res.json();
        setFaqs(data);
      }
    } catch (err) {
      console.error("Failed to fetch FAQs:", err);
    }
  };

  // Fetch Ticket History
  const fetchHistory = async () => {
    try {
      const res = await fetch(`${API_BASE}/tickets/history`);
      if (res.ok) {
        const data = await res.json();
        setTicketHistory(data);
      }
    } catch (err) {
      console.error("Failed to fetch ticket history:", err);
    }
  };

  // Submit Ticket Classification Request
  const handleSubmitTicket = async (queryToSubmit) => {
    const text = queryToSubmit || ticketQuery;
    if (!text.trim()) {
      setErrorMsg("Please enter support ticket text before submitting.");
      return;
    }

    setErrorMsg('');
    setIsLoading(true);

    try {
      const res = await fetch(`${API_BASE}/tickets/classify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_query: text.trim() })
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "Classification failed.");
      }

      const data = await res.json();
      setClassificationResult(data);
      fetchHistory(); // Refresh history timeline
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  // Handle Admin FAQ Actions
  const handleSaveFaq = async (e) => {
    e.preventDefault();
    if (!faqForm.category || !faqForm.question || !faqForm.answer) {
      setAdminMsg("All fields (Category, Question, Answer) are required.");
      return;
    }

    try {
      let res;
      if (editingFaq) {
        res = await fetch(`${API_BASE}/faqs/${editingFaq.id}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(faqForm)
        });
      } else {
        res = await fetch(`${API_BASE}/faqs`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(faqForm)
        });
      }

      if (!res.ok) throw new Error("Failed to save FAQ.");

      setAdminMsg(editingFaq ? "FAQ updated successfully! AI Index rebuilt." : "New FAQ added! AI Index rebuilt.");
      setFaqForm({ category: '', question: '', answer: '' });
      setEditingFaq(null);
      fetchFaqs();
    } catch (err) {
      setAdminMsg(`Error: ${err.message}`);
    }
  };

  const handleDeleteFaq = async (id) => {
    if (!confirm("Are you sure you want to delete this FAQ?")) return;
    try {
      const res = await fetch(`${API_BASE}/faqs/${id}`, { method: 'DELETE' });
      if (res.ok) {
        setAdminMsg("FAQ deleted successfully and vector index rebuilt.");
        fetchFaqs();
      }
    } catch (err) {
      setAdminMsg(`Delete error: ${err.message}`);
    }
  };

  const handleRebuildEmbeddings = async () => {
    setAdminMsg("Rebuilding Sentence Transformer embeddings...");
    try {
      const res = await fetch(`${API_BASE}/faqs/rebuild-embeddings`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setAdminMsg(data.message);
      }
    } catch (err) {
      setAdminMsg("Rebuild failed.");
    }
  };

  // Fetch Analytics & Run K-Means Clustering
  const openAnalyticsModal = async () => {
    setIsAnalyticsOpen(true);
    try {
      const res = await fetch(`${API_BASE}/analytics/distribution`);
      if (res.ok) {
        const data = await res.json();
        setAnalyticsData(data);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const runTicketClustering = async () => {
    setIsClusteringLoading(true);
    try {
      const res = await fetch(`${API_BASE}/tickets/cluster?k=3`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setClusterData(data);
      } else {
        const errData = await res.json();
        alert(errData.detail || "Clustering failed.");
      }
    } catch (err) {
      console.error(err);
    } finally {
      setIsClusteringLoading(false);
    }
  };

  // Render Chart when Analytics Data is Available
  useEffect(() => {
    if (isAnalyticsOpen && analyticsData && chartRef.current) {
      if (chartInstance.current) chartInstance.current.destroy();

      const ctx = chartRef.current.getContext('2d');
      const labels = analyticsData.category_distribution.map(c => c.category);
      const counts = analyticsData.category_distribution.map(c => c.count);

      chartInstance.current = new Chart(ctx, {
        type: 'doughnut',
        data: {
          labels: labels,
          datasets: [{
            data: counts,
            backgroundColor: ['#6366f1', '#10b981', '#f59e0b', '#ec4899', '#06b6d4', '#8b5cf6'],
            borderWidth: 0
          }]
        },
        options: {
          responsive: true,
          plugins: {
            legend: { position: 'bottom', labels: { color: '#f8fafc' } }
          }
        }
      });
    }
  }, [isAnalyticsOpen, analyticsData]);

  // Derived FAQ Categories
  const categories = ['All', ...new Set(faqs.map(f => f.category))];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
      
      {/* HEADER */}
      <header className="header">
        <div className="brand">
          <div className="brand-icon">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 2a10 10 0 1 0 10 10H12V2z"></path>
              <path d="M12 12L2.1 12"></path>
              <path d="M12 12l4.3-8.7"></path>
            </svg>
          </div>
          <span className="brand-title">AI Helpdesk Ticket Assistant</span>
        </div>

        <div className="header-actions">
          <div className="badge-info">
            <span>Model: all-MiniLM-L6-v2</span>
            <span style={{ opacity: 0.5 }}>|</span>
            <span>Threshold: 0.75</span>
          </div>

          <button className="btn" onClick={openAnalyticsModal}>
            📊 Analytics & Clustering
          </button>

          <button className="btn btn-primary" onClick={() => { setIsAdminOpen(true); setAdminMsg(''); }}>
            ⚙️ Admin FAQs
          </button>
        </div>
      </header>

      {/* MAIN 3-PANEL LAYOUT */}
      <main className="main-container">

        {/* LEFT PANEL: FAQ CATEGORIES & TICKET HISTORY */}
        <section className="glass-panel">
          <h2 className="panel-title">
            <span>📚 Knowledge Base & History</span>
          </h2>

          <div className="preset-label" style={{ marginBottom: 8 }}>Filter FAQs by Category</div>
          <div className="category-chips">
            {categories.map(cat => (
              <span
                key={cat}
                className={`chip ${selectedCategory === cat ? 'active' : ''}`}
                onClick={() => setSelectedCategory(cat)}
              >
                {cat}
              </span>
            ))}
          </div>

          <div className="panel-title" style={{ fontSize: '0.95rem', marginTop: 12 }}>
            <span>🕒 Recent Submissions ({ticketHistory.length})</span>
          </div>

          <div className="history-list">
            {ticketHistory.length === 0 ? (
              <div style={{ color: 'var(--text-dim)', fontSize: '0.85rem', textAlign: 'center', padding: '20px 0' }}>
                No recent tickets submitted yet.
              </div>
            ) : (
              ticketHistory.map(ticket => (
                <div
                  key={ticket.id}
                  className="history-item"
                  onClick={() => { setTicketQuery(ticket.user_query); handleSubmitTicket(ticket.user_query); }}
                >
                  <div className="history-query">"{ticket.user_query}"</div>
                  <div className="history-meta">
                    <span className={ticket.status === 'Matched' ? 'badge-matched' : 'badge-escalated'}>
                      {ticket.status}
                    </span>
                    <span style={{ color: 'var(--text-dim)' }}>
                      {ticket.predicted_category} ({Math.round(ticket.similarity_score * 100)}%)
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </section>

        {/* CENTER PANEL: TICKET SUBMISSION WORKBENCH */}
        <section className="glass-panel">
          <h2 className="panel-title">
            <span>🎫 Ticket Submission</span>
          </h2>

          {errorMsg && (
            <div style={{
              background: 'rgba(239, 68, 68, 0.15)',
              border: '1px solid rgba(239, 68, 68, 0.4)',
              color: '#fca5a5',
              padding: '12px',
              borderRadius: 'var(--radius-sm)',
              marginBottom: '16px',
              fontSize: '0.875rem'
            }}>
              ⚠️ {errorMsg}
            </div>
          )}

          <textarea
            className="ticket-box"
            placeholder="Describe your technical support issue or question here... (e.g. 'I forgot my password')"
            value={ticketQuery}
            onChange={(e) => setTicketQuery(e.target.value)}
          />

          <div className="preset-queries">
            <div className="preset-label">Quick Example Tickets (Click to load):</div>
            {PRESET_QUERIES.map((preset, idx) => (
              <button
                key={idx}
                className="preset-btn"
                onClick={() => { setTicketQuery(preset); handleSubmitTicket(preset); }}
              >
                🔹 "{preset}"
              </button>
            ))}
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 'auto' }}>
            <button
              className="btn"
              onClick={() => { setTicketQuery(''); setClassificationResult(null); setErrorMsg(''); }}
            >
              Clear
            </button>

            <button
              className="btn btn-primary"
              onClick={() => handleSubmitTicket()}
              disabled={isLoading}
              style={{ minWidth: '160px', justifyContent: 'center' }}
            >
              {isLoading ? <div className="spinner"></div> : "🔍 Analyze Ticket"}
            </button>
          </div>
        </section>

        {/* RIGHT PANEL: PREDICTED RESULT & ANSWER */}
        <section className="glass-panel">
          <h2 className="panel-title">
            <span>🤖 AI Prediction & Answer</span>
          </h2>

          {!classificationResult ? (
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              flex: 1,
              color: 'var(--text-dim)',
              textAlign: 'center',
              padding: '40px 20px'
            }}>
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" style={{ marginBottom: 12, opacity: 0.5 }}>
                <circle cx="11" cy="11" r="8"></circle>
                <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
              </svg>
              <p>Submit a support ticket query to see automated category prediction, cosine similarity score, and knowledge base answers.</p>
            </div>
          ) : (
            <div className="result-card">
              {/* STATUS & CATEGORY */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className={classificationResult.status === 'Matched' ? 'badge-matched' : 'badge-escalated'} style={{ fontSize: '0.9rem', padding: '4px 12px' }}>
                  {classificationResult.status === 'Matched' ? '✓ FAQ Matched' : '⚠️ Escalation Recommended'}
                </span>
                <span style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--accent-cyan)' }}>
                  Category: {classificationResult.predicted_category}
                </span>
              </div>

              {/* SIMILARITY SCORE METER */}
              <div className="score-container">
                <div className="score-header">
                  <span>Cosine Similarity Score</span>
                  <span className="score-value" style={{
                    color: classificationResult.similarity_score >= classificationResult.threshold ? 'var(--accent-success)' : 'var(--accent-warning)'
                  }}>
                    {(classificationResult.similarity_score * 100).toFixed(1)}%
                  </span>
                </div>

                <div className="meter-bg">
                  <div
                    className="meter-fill"
                    style={{
                      width: `${Math.min(classificationResult.similarity_score * 100, 100)}%`,
                      background: classificationResult.similarity_score >= classificationResult.threshold
                        ? 'linear-gradient(90deg, #10b981, #059669)'
                        : 'linear-gradient(90deg, #f59e0b, #d97706)'
                    }}
                  />
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-dim)', textAlign: 'right' }}>
                  Required Threshold: {(classificationResult.threshold * 100).toFixed(0)}%
                </div>
              </div>

              {/* RETRIEVED ANSWER OR RECOMMENDATION */}
              <div>
                <div className="preset-label" style={{ marginBottom: 6 }}>
                  {classificationResult.matched_faq ? 'Knowledge Base Answer:' : 'System Recommendation:'}
                </div>

                <div className="answer-box" style={{
                  borderLeftColor: classificationResult.status === 'Matched' ? 'var(--accent-success)' : 'var(--accent-warning)'
                }}>
                  {classificationResult.matched_faq
                    ? classificationResult.matched_faq.answer
                    : classificationResult.recommendation}
                </div>
              </div>

              {/* MATCHED QUESTION IF AVAILABLE */}
              {classificationResult.matched_faq && (
                <div style={{ fontSize: '0.825rem', color: 'var(--text-muted)', background: 'rgba(255,255,255,0.03)', padding: 10, borderRadius: 8 }}>
                  <strong>Matched FAQ Question:</strong> "{classificationResult.matched_faq.question}"
                </div>
              )}
            </div>
          )}
        </section>

      </main>

      {/* ADMIN FAQ MANAGEMENT MODAL */}
      {isAdminOpen && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
              <h2 style={{ fontSize: '1.25rem' }}>⚙️ Knowledge Base Admin (SQLite FAQs)</h2>
              <button className="btn" onClick={() => setIsAdminOpen(false)}>✕ Close</button>
            </div>

            {adminMsg && (
              <div style={{
                background: 'rgba(99, 102, 241, 0.15)',
                border: '1px solid var(--accent-primary)',
                color: '#a5b4fc',
                padding: 12,
                borderRadius: 'var(--radius-sm)',
                marginBottom: 16,
                fontSize: '0.875rem'
              }}>
                ℹ️ {adminMsg}
              </div>
            )}

            {/* ADD / EDIT FORM */}
            <form onSubmit={handleSaveFaq} style={{ background: 'rgba(15, 23, 42, 0.5)', padding: 16, borderRadius: 'var(--radius-md)', marginBottom: 20 }}>
              <h3 style={{ fontSize: '1rem', marginBottom: 12 }}>
                {editingFaq ? '✏️ Edit FAQ Record' : '➕ Add New FAQ Record'}
              </h3>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: 12 }}>
                <div className="form-group">
                  <label className="preset-label">Category</label>
                  <input
                    className="form-input"
                    placeholder="e.g. Account, Leave, VPN"
                    value={faqForm.category}
                    onChange={e => setFaqForm({ ...faqForm, category: e.target.value })}
                  />
                </div>

                <div className="form-group">
                  <label className="preset-label">Question</label>
                  <input
                    className="form-input"
                    placeholder="e.g. How do I reset my password?"
                    value={faqForm.question}
                    onChange={e => setFaqForm({ ...faqForm, question: e.target.value })}
                  />
                </div>
              </div>

              <div className="form-group">
                <label className="preset-label">Answer</label>
                <textarea
                  className="form-input"
                  style={{ minHeight: 70 }}
                  placeholder="Detailed answer text..."
                  value={faqForm.answer}
                  onChange={e => setFaqForm({ ...faqForm, answer: e.target.value })}
                />
              </div>

              <div style={{ display: 'flex', gap: 10 }}>
                <button type="submit" className="btn btn-primary">
                  {editingFaq ? 'Update FAQ' : 'Create FAQ'}
                </button>
                {editingFaq && (
                  <button type="button" className="btn" onClick={() => { setEditingFaq(null); setFaqForm({ category: '', question: '', answer: '' }); }}>
                    Cancel Edit
                  </button>
                )}
                <button type="button" className="btn" style={{ marginLeft: 'auto' }} onClick={handleRebuildEmbeddings}>
                  🔄 Rebuild Vector Index
                </button>
              </div>
            </form>

            {/* FAQ TABLE */}
            <h3 style={{ fontSize: '1rem', marginBottom: 10 }}>Existing FAQs ({faqs.length})</h3>
            <table className="table-custom">
              <thead>
                <tr>
                  <th>Category</th>
                  <th>Question</th>
                  <th>Answer</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {faqs.map(faq => (
                  <tr key={faq.id}>
                    <td style={{ fontWeight: 600, color: 'var(--accent-cyan)' }}>{faq.category}</td>
                    <td>{faq.question}</td>
                    <td style={{ color: 'var(--text-muted)' }}>{faq.answer}</td>
                    <td style={{ textAlign: 'right', whiteSpace: 'nowrap' }}>
                      <button className="btn" style={{ padding: '4px 8px', fontSize: '0.75rem', marginRight: 6 }} onClick={() => { setEditingFaq(faq); setFaqForm({ category: faq.category, question: faq.question, answer: faq.answer }); }}>
                        Edit
                      </button>
                      <button className="btn" style={{ padding: '4px 8px', fontSize: '0.75rem', background: 'rgba(239, 68, 68, 0.2)', color: '#fca5a5' }} onClick={() => handleDeleteFaq(faq.id)}>
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ANALYTICS & CLUSTERING MODAL */}
      {isAnalyticsOpen && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
              <h2 style={{ fontSize: '1.25rem' }}>📊 Ticket Analytics & K-Means Clustering</h2>
              <button className="btn" onClick={() => setIsAnalyticsOpen(false)}>✕ Close</button>
            </div>

            {analyticsData && (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 24 }}>
                <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: 16, borderRadius: 12, border: '1px solid var(--border-light)' }}>
                  <div className="preset-label">Total Tickets Processed</div>
                  <div style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--accent-primary)', marginTop: 4 }}>
                    {analyticsData.total_tickets}
                  </div>
                </div>

                <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: 16, borderRadius: 12, border: '1px solid var(--border-light)' }}>
                  <div className="preset-label">Successful Match Rate</div>
                  <div style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--accent-success)', marginTop: 4 }}>
                    {analyticsData.match_rate_percentage}%
                  </div>
                </div>

                <div style={{ background: 'rgba(15, 23, 42, 0.6)', padding: 16, borderRadius: 12, border: '1px solid var(--border-light)' }}>
                  <div className="preset-label">Escalated Tickets</div>
                  <div style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--accent-warning)', marginTop: 4 }}>
                    {analyticsData.escalated_count}
                  </div>
                </div>
              </div>
            )}

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24 }}>
              {/* CATEGORY DISTRIBUTION CHART */}
              <div style={{ background: 'rgba(15, 23, 42, 0.5)', padding: 16, borderRadius: 12, border: '1px solid var(--border-light)' }}>
                <h3 style={{ fontSize: '0.95rem', marginBottom: 12 }}>Category Distribution</h3>
                <canvas ref={chartRef} height="220"></canvas>
              </div>

              {/* K-MEANS CLUSTERING PANEL */}
              <div style={{ background: 'rgba(15, 23, 42, 0.5)', padding: 16, borderRadius: 12, border: '1px solid var(--border-light)', display: 'flex', flexDirection: 'column' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                  <h3 style={{ fontSize: '0.95rem' }}>AI Ticket Clustering (K-Means)</h3>
                  <button className="btn btn-primary" style={{ fontSize: '0.75rem', padding: '4px 10px' }} onClick={runTicketClustering} disabled={isClusteringLoading}>
                    {isClusteringLoading ? 'Running...' : 'Run Clustering'}
                  </button>
                </div>

                <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: 12 }}>
                  Groups historical support tickets into clusters to discover emerging recurring support issues.
                </p>

                {!clusterData ? (
                  <div style={{ fontSize: '0.825rem', color: 'var(--text-dim)', textAlign: 'center', margin: 'auto 0' }}>
                    Click "Run Clustering" to analyze submitted ticket query patterns.
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 10, overflowY: 'auto', maxHeight: 240 }}>
                    {clusterData.clusters.map(cluster => (
                      <div key={cluster.cluster_id} style={{ background: 'rgba(30, 41, 59, 0.8)', padding: 10, borderRadius: 8, borderLeft: '3px solid var(--accent-primary)' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.825rem', fontWeight: 600 }}>
                          <span>Cluster #{cluster.cluster_id}</span>
                          <span style={{ color: 'var(--accent-cyan)' }}>{cluster.ticket_count} tickets</span>
                        </div>
                        <div style={{ fontSize: '0.775rem', color: 'var(--text-muted)', marginTop: 4 }}>
                          Keywords: {cluster.theme_keywords.join(', ')}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

          </div>
        </div>
      )}

    </div>
  );
}

// Render React Application
ReactDOM.createRoot(document.getElementById('root')).render(<App />);
