import React, { useState } from "react";
import { Link } from "react-router-dom";

function Signup({ onLogin }) {
  const [formData, setFormData] = useState({
    fullName: "",
    email: "",
    password: "",
    confirmPassword: "",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
    setError("");
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    if (formData.password !== formData.confirmPassword) {
      setError("Passwords don't match!");
      setLoading(false);
      return;
    }

    if (formData.password.length < 6) {
      setError("Password must be at least 6 characters long!");
      setLoading(false);
      return;
    }

    // Simulate API call
    setTimeout(() => {
      const savedUsers = JSON.parse(localStorage.getItem("careerUsers") || "[]");
      
      // Check if email already exists
      if (savedUsers.find(u => u.email === formData.email)) {
        setError("Email already exists! Please use a different email.");
        setLoading(false);
        return;
      }

      // Create new user
      const newUser = {
        id: Date.now(),
        fullName: formData.fullName,
        email: formData.email,
        joinedDate: new Date().toISOString(),
        plan: "free", // free, premium, etc.
      };

      // Save to localStorage
      const updatedUsers = [...savedUsers, newUser];
      localStorage.setItem("careerUsers", JSON.stringify(updatedUsers));
      localStorage.setItem("careerPassword", formData.password);
      localStorage.setItem("careerUser", JSON.stringify(newUser));
      
      onLogin(newUser);
      setLoading(false);
    }, 1000);
  };

  return (
    <div className="auth-container">
      <div className="auth-card">
        <div className="auth-header">
          <h1>🌟 Join CareerPath AI</h1>
          <p>Create your account and start your career journey</p>
        </div>

        {error && <div className="error-message">{error}</div>}

        <form onSubmit={handleSubmit} className="auth-form">
          <div className="form-group">
            <label>👤 Full Name</label>
            <input
              type="text"
              name="fullName"
              value={formData.fullName}
              onChange={handleChange}
              required
              placeholder="Enter your full name"
            />
          </div>

          <div className="form-group">
            <label>📧 Email Address</label>
            <input
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              required
              placeholder="Enter your email"
            />
          </div>

          <div className="form-group">
            <label>🔒 Password</label>
            <input
              type="password"
              name="password"
              value={formData.password}
              onChange={handleChange}
              required
              placeholder="Create a password (min. 6 characters)"
              minLength="6"
            />
          </div>

          <div className="form-group">
            <label>✅ Confirm Password</label>
            <input
              type="password"
              name="confirmPassword"
              value={formData.confirmPassword}
              onChange={handleChange}
              required
              placeholder="Confirm your password"
              minLength="6"
            />
          </div>

          <button type="submit" disabled={loading} className="auth-btn">
            {loading ? "🔄 Creating Account..." : "🎯 Create Account"}
          </button>
        </form>

        <div className="auth-footer">
          <p>
            Already have an account?{" "}
            <Link to="/login" className="auth-link">
              Sign in here
            </Link>
          </p>
        </div>

        <div className="features-list">
          <h4>What you'll get:</h4>
          <ul>
            <li>🎯 Personalized career recommendations</li>
            <li>📊 Detailed skill analysis</li>
            <li>🚀 Actionable career plans</li>
            <li>💼 Job market insights</li>
            <li>📈 Progress tracking</li>
          </ul>
        </div>
      </div>
    </div>
  );
}

export default Signup;