module jinitsnet

go 1.24

require tailscale.com v1.82.0

// gomobile bind ko golang.org/x/mobile module graph me chahiye,
// warna CI me bind fail hota hai ("requires golang.org/x/mobile").
// Version CI me `go get golang.org/x/mobile@latest` + tidy se pin hoga.
tool golang.org/x/mobile/cmd/gobind
