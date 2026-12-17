import React from 'react';

export default class ErrorBoundary extends React.Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error) {
    console.error(error);
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center text-center gap-3 p-6">
        <h1 className="text-xl font-black text-gray-900">This page could not be shown</h1>
        <p className="text-sm text-gray-600">Reloading usually fixes it. Your complaints are safe.</p>
        <button onClick={() => window.location.reload()} className="btn-primary">Reload page</button>
      </div>
    );
  }
}
