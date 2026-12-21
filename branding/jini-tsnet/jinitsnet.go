// HEY JINI embedded tsnet (Hero order 22 Dec 2026): app khud tailnet
// member bane "hey-jini" naam se — alag Tailscale app/VPN on nahi.
// Userspace WireGuard (tsnet), koi system VPN slot nahi.
// Tailnet par :8767 suno, har request 127.0.0.1:8767 (Jarvis bridge)
// ko proxy karo, saath me token + asal source IP header me — bridge
// wahi dekh kar paired Strider pehchanta hai (pin allowlist).
package jinitsnet

import (
	"context"
	"fmt"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"strings"
	"sync"
	"time"

	"tailscale.com/tsnet"
)

var (
	mu     sync.Mutex
	srv    *tsnet.Server
	token  string
	status = "band"
)

func refreshStatus() string {
	if srv == nil {
		return status
	}
	lc, err := srv.LocalClient()
	if err != nil {
		return "error: " + err.Error()
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	st, err := lc.Status(ctx)
	if err != nil {
		return "error: " + err.Error()
	}
	if st.AuthURL != "" {
		status = "auth:" + st.AuthURL
	} else if len(st.TailscaleIPs) > 0 {
		status = "running:" + st.TailscaleIPs[0].String()
	} else {
		status = "state:" + st.BackendState
	}
	return status
}

// Start tsnet node chalu karta hai. Return: "auth:<url>" (Hero ek baar
// approve kare), "running:<tailnet-ip>", ya "error:<wajah>".
func Start(dir, tok string) string {
	mu.Lock()
	defer mu.Unlock()
	token = tok
	if srv != nil {
		return refreshStatus()
	}
	s := &tsnet.Server{
		Dir:      dir,
		Hostname: "hey-jini",
	}
	if err := s.Start(); err != nil {
		status = "error: " + err.Error()
		return status
	}
	srv = s
	go serve()
	// AuthURL aane me thoda samay lag sakta hai — chhota intezaar
	for i := 0; i < 20; i++ {
		st := refreshStatus()
		if strings.HasPrefix(st, "auth:") || strings.HasPrefix(st, "running:") {
			return st
		}
		time.Sleep(500 * time.Millisecond)
	}
	return refreshStatus()
}

func serve() {
	ln, err := srv.Listen("tcp", ":8767")
	if err != nil {
		mu.Lock()
		status = "error: listen " + err.Error()
		mu.Unlock()
		return
	}
	target, _ := url.Parse("http://127.0.0.1:8767")
	proxy := httputil.NewSingleHostReverseProxy(target)
	orig := proxy.Director
	proxy.Director = func(r *http.Request) {
		src := r.RemoteAddr
		if h, _, err := net.SplitHostPort(src); err == nil {
			src = h
		}
		orig(r)
		r.Header.Set("X-Strider-Tsnet-Token", token)
		r.Header.Set("X-Strider-Source", src)
	}
	proxy.ErrorHandler = func(w http.ResponseWriter, r *http.Request, err error) {
		w.WriteHeader(http.StatusBadGateway)
		fmt.Fprint(w, `{"error":"bridge band hai"}`)
	}
	_ = http.Serve(ln, proxy)
}

// Status asal haal deta hai — jhootha green nahi.
func Status() string {
	mu.Lock()
	defer mu.Unlock()
	return refreshStatus()
}

func Stop() {
	mu.Lock()
	defer mu.Unlock()
	if srv != nil {
		_ = srv.Close()
		srv = nil
	}
	status = "band"
}
