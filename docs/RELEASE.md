# Release kaise banta hai

## Versioning
`version.json` hi sach hai: `version_code` har release par +1,
`version_name` x.y.z. App ka versionCode/versionName yahin se aata hai.

## Debug build
Har `main` push par `.github/workflows/build.yml` debug APK banata hai
aur artifact me deta hai.

## Release build
1. `version.json` me version badhao, commit karo.
2. Tag banao: `git tag v0.1.0 && git push origin v0.1.0`
   (ya Actions tab se "Release APK" haath se chalao — tab APK artifact
   me milega, GitHub Release nahi banega).
3. Workflow release APK bana kar GitHub Release me laga deta hai.

## Signing — malik ka step
Keystore kabhi repo me nahi jata. Signed release ke liye GitHub repo
Settings → Secrets and variables → Actions me ye secrets daalo:

- `RELEASE_KEYSTORE_BASE64` — keystore file ka base64
- `RELEASE_STORE_PASSWORD`
- `RELEASE_KEY_ALIAS`
- `RELEASE_KEY_PASSWORD`

Secret na ho to workflow warning ke saath **unsigned** APK banata hai —
woh test ke liye hai, baantne ke liye nahi. Keystore banana aur
secrets daalna malik ka kaam hai; koi key yahan invent nahi ki gayi.
