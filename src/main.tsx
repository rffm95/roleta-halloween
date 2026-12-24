import {Component, ReactNode, StrictMode} from 'react';
import {createRoot} from 'react-dom/client';
import App from './App.tsx';
import {scheduleReload} from './keepAwake';
import './index.css';

// If anything in the roulette crashes, reload the page after a few seconds
// instead of leaving a black screen on the bar TV.
class ReloadOnCrash extends Component<{children: ReactNode}, {crashed: boolean}> {
  declare props: {children: ReactNode};
  state = {crashed: false};
  static getDerivedStateFromError() {
    return {crashed: true};
  }
  componentDidCatch() {
    scheduleReload(5000);
  }
  render() {
    return this.state.crashed ? <div style={{color: '#facc15', textAlign: 'center', marginTop: '45vh', fontFamily: 'sans-serif'}}>A RECARREGAR...</div> : this.props.children;
  }
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ReloadOnCrash>
      <App />
    </ReloadOnCrash>
  </StrictMode>,
);
