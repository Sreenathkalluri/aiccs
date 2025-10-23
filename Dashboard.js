import React, { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";

function Dashboard({ user, onLogout }) {
  const [careerHistory, setCareerHistory] = useState([]);
  const navigate = useNavigate();

  useEffect(() => {
    const savedHistory = localStorage.getItem("careerHistory");
    if (savedHistory) {
      setCareerHistory(JSON.parse(savedHistory));
    }
  }, []);

  const handleLogout = () => {
    onLogout();
    navigate("/login");
  };

  const clearHistory = () => {
    setCareerHistory([]);
    localStorage.removeItem("careerHistory");
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="dashboard-container">
      {/* Header */}
      <header className="dashboard-header">
        <div className="header-content">
          <h1>🎯 CareerPath AI Dashboard</h1>
          <div className="user-menu">
            <span>Welcome, {user.fullName}!</span>
            <button onClick={handleLogout} className="logout-btn">🚪 Logout</button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="dashboard-content">
        {/* Welcome Card */}
        <div className="welcome-card">
          <div className="welcome-content">
            <h2>Hello, {user.fullName}! 👋</h2>
            <p>Ready to discover your ideal career path? Get personalized AI-powered recommendations.</p>
            <Link to="/career-counselor" className="cta-button">
              🚀 Get Career Recommendations
            </Link>
          </div>
          <div className="welcome-stats">
            <div className="stat">
              <h3>{careerHistory.length}</h3>
              <p>Career Analyses</p>
            </div>
            <div className="stat">
              <h3>🎯</h3>
              <p>AI Powered</p>
            </div>
            <div className="stat">
              <h3>⭐</h3>
              <p>Free Plan</p>
            </div>
          </div>
        </div>

        {/* Recent Analyses */}
        <div className="analyses-section">
          <div className="section-header">
            <h2>📋 Recent Career Analyses</h2>
            {careerHistory.length > 0 && (
              <button onClick={clearHistory} className="clear-btn">
                🗑️ Clear History
              </button>
            )}
          </div>

          {careerHistory.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">📊</div>
              <h3>No career analyses yet</h3>
              <p>Start your first career analysis to see your recommendations here.</p>
              <Link to="/career-counselor" className="cta-button">
                Start First Analysis
              </Link>
            </div>
          ) : (
            <div className="analyses-grid">
              {careerHistory.slice(0, 6).map((analysis) => (
                <div key={analysis.id} className="analysis-card">
                  <div className="analysis-header">
                    <h4>{analysis.interests}</h4>
                    <span className="analysis-date">
                      {formatDate(analysis.timestamp)}
                    </span>
                  </div>
                  <div className="analysis-details">
                    <p><strong>Strengths:</strong> {analysis.strengths}</p>
                    <p><strong>Goals:</strong> {analysis.goals}</p>
                  </div>
                  <div className="analysis-actions">
                    <Link 
                      to="/career-counselor" 
                      state={{ analysis }}
                      className="view-btn"
                    >
                      📖 View Details
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className="actions-section">
          <h2>⚡ Quick Actions</h2>
          <div className="actions-grid">
            <Link to="/career-counselor" className="action-card">
              <div className="action-icon">🎯</div>
              <h3>New Career Analysis</h3>
              <p>Get personalized career recommendations</p>
            </Link>
            
            {/* Skills Assessment - NOW AVAILABLE AND WORKING */}
            <Link to="/skills-assessment" className="action-card">
              <div className="action-icon">📊</div>
              <h3>Skills Assessment</h3>
              <p>Comprehensive skills evaluation</p>
              <div className="available-badge">Available Now</div>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Dashboard;