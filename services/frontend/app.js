"use strict";

const list = document.querySelector("#products");
const message = document.querySelector("#message");
const template = document.querySelector("#product-template");

const money = (cents) =>
  (cents / 100).toLocaleString("en-US", { style: "currency", currency: "USD" });

function show(text, isError = false) {
  message.textContent = text;
  message.classList.toggle("error", isError);
}

async function callApi(path, options) {
  let response;
  try {
    response = await fetch(window.SHOP_API_URL + path, options);
  } catch {
    throw new Error("The shop cannot be reached. Please try again.");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const reason = typeof body.detail === "string" ? body.detail : "Please check your input.";
    throw new Error(reason);
  }
  return body;
}

function productCard(product) {
  const card = template.content.cloneNode(true);
  // textContent, not innerHTML: product text must never run as code.
  card.querySelector("h2").textContent = product.name;
  card.querySelector(".description").textContent = product.description;
  card.querySelector(".price").textContent = money(product.price_cents);
  card.querySelector(".stock").textContent =
    product.stock > 0 ? `${product.stock} in stock` : "Sold out";
  const button = card.querySelector("button");
  button.disabled = product.stock === 0;
  button.setAttribute("aria-label", `Buy ${product.name}`);

  card.querySelector("form").addEventListener("submit", async (event) => {
    event.preventDefault();
    button.disabled = true; // prevents a second order by double click
    const quantity = Number(new FormData(event.target).get("quantity"));
    try {
      const order = await callApi("/api/orders", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ product_id: product.id, quantity }),
      });
      show(`Order ${order.id} placed: ${order.quantity} x ${order.product_name}, ${money(order.total_cents)}`);
      await loadProducts();
    } catch (error) {
      show(error.message, true);
      button.disabled = false;
    }
  });
  return card;
}

async function loadProducts() {
  const products = await callApi("/api/products");
  list.replaceChildren(...products.map(productCard));
}

loadProducts().catch((error) => show(error.message, true));
