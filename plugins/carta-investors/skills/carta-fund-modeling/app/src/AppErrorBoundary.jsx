import React from "react";
import { showFailureScreen } from "./failure-screen.js";

/** Catches a render error anywhere in the app. React unmounts a tree whose render throws, which
 *  leaves a blank page, so this shows the fallback screen in its place. */
export default class AppErrorBoundary extends React.Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error) {
    showFailureScreen((error && error.message) || String(error));
  }

  render() {
    return this.state.failed ? null : this.props.children;
  }
}
