// During development the page and the API use different ports. Later the
// ingress serves both from one address, so the API address is empty.
window.SHOP_API_URL = location.port === "3000" ? "http://localhost:8000" : "";
