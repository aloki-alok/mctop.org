const answer = location.search.slice(1);
history.replaceState(null, "", location.pathname);
const channel = new BroadcastChannel("mctop-sign-in");
channel.postMessage(answer);
channel.close();
setTimeout(() => window.close(), 300);
