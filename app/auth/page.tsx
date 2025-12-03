"use client";
import { useState } from "react";
import axios from "axios";               // ✅ Added axios import
import "../../styles/auth.css";

export default function AuthPage() {
  const [rightActive, setRightActive] = useState(false);
  const [selectedRole, setSelectedRole] = useState("");
  const [signupSuccess, setSignupSuccess] = useState(false);

  // ============================
  // ⭐ SIGNUP USING AXIOS
  // ============================
  const handleSignup = async () => {
    try {
      setSignupSuccess(true);

      // Example API URL — change it to your backend
      const response = await axios.post("http://localhost:8000/signup", {
        name: "test",         // you can replace these with actual form values
        email: "test@mail.com",
        password: "123",
      });

      console.log("Signup success:", response.data);

      // After 1 second, switch back to login page
      setTimeout(() => {
        setSignupSuccess(false);
        setRightActive(false);
      }, 1200);

    } catch (error) {
      console.error("Signup failed:", error);
      setSignupSuccess(false);
    }
  };

  // ============================
  // ⭐ LOGIN USING AXIOS
  // ============================
  const handleLogin = async () => {
    try {
      const response = await axios.post("http://localhost:8000/login", {
        role: selectedRole,
        email: "test@mail.com", // replace with user input
        password: "123",
      });

      console.log("Login success:", response.data);
      alert("Login Successful");

    } catch (error) {
      console.error("Login failed:", error);
      alert("Login Failed");
    }
  };

  return (
    <div className="auth-wrapper">
      <div className={`container ${rightActive ? "right-panel-active" : ""}`}>

        {/* SIGN UP FORM */}
        <div className="form-container sign-up-container">
          <form className="form-box" onSubmit={(e) => e.preventDefault()}>
            <h1>Create Account</h1>

            <input type="text" placeholder="Name" required />
            <input type="email" placeholder="Email" required />
            <input type="password" placeholder="Password" required />

            {/* SUCCESS MESSAGE */}
            {signupSuccess && (
              <p className="success-msg">Signup Successful! Redirecting...</p>
            )}

            <button
              type="button"
              className="btn"
              onClick={handleSignup}
              disabled={signupSuccess}
            >
              {signupSuccess ? "Processing..." : "Sign Up"}
            </button>
          </form>
        </div>

        {/* SIGN IN FORM */}
        <div className="form-container sign-in-container">
          <form className="form-box" onSubmit={(e) => e.preventDefault()}>
            <h1>Welcome Back!</h1>

            {/* BEFORE ROLE SELECT */}
            {selectedRole === "" && (
              <>
                <p className="muted">Select your role to continue</p>

                <div className="role-buttons">
                  <button type="button" className="role-btn" onClick={() => setSelectedRole("Parent")}>Parent</button>
                  <button type="button" className="role-btn" onClick={() => setSelectedRole("Teacher")}>Teacher</button>
                  <button type="button" className="role-btn" onClick={() => setSelectedRole("Admin")}>Admin</button>
                  <button type="button" className="role-btn" onClick={() => setSelectedRole("Student")}>Student</button>
                </div>
              </>
            )}

            {/* AFTER ROLE SELECT */}
            {selectedRole !== "" && (
              <div className="dynamic-form">
                <h3 className="selected-role-title">{selectedRole} Login</h3>

                {selectedRole === "Student" && (
                  <>
                    <input type="text" placeholder="Student ID" required />
                    <input type="password" placeholder="Password" required />
                  </>
                )}

                {selectedRole === "Teacher" && (
                  <>
                    <input type="text" placeholder="Teacher ID" required />
                    <input type="password" placeholder="Password" required />
                  </>
                )}

                {(selectedRole === "Parent" || selectedRole === "Admin") && (
                  <>
                    <input type="email" placeholder="Email" required />
                    <input type="password" placeholder="Password" required />
                  </>
                )}
              </div>
            )}

            {/* LOGIN BUTTON */}
            <button type="button" className="btn" onClick={handleLogin}>
              Login
            </button>

            {/* FORGOT PASSWORD */}
            {selectedRole !== "" && (
              <p className="forgot-password">
                <a href="#" className="forgot-link">Forgot Password?</a>
              </p>
            )}

            {/* BACK BUTTON */}
            {selectedRole !== "" && (
              <button
                type="button"
                className="ghost small-back"
                onClick={() => setSelectedRole("")}
              >
                ← Choose another role
              </button>
            )}
          </form>
        </div>

        {/* OVERLAY */}
        <div className="overlay-container">
          <div className="overlay">

            <div className="overlay-panel overlay-left">
              <h1>Welcome Back!</h1>
              <p>If you already have an account, login here</p>
              <button type="button" className="ghost" onClick={() => setRightActive(false)}>
                Login
              </button>
            </div>

            <div className="overlay-panel overlay-right">
              <h1>Hello, Everyone!</h1>
              <p>Enter your details to get started.</p>
              <button type="button" className="ghost" onClick={() => setRightActive(true)}>
                Sign Up
              </button>
            </div>

          </div>
        </div>

      </div>
    </div>
  );
}
