(function () {
  "use strict";

  const cart = {}; // id -> { name, price, qty }
  const cartItems = document.getElementById("cart-items");
  const cartEmpty = document.getElementById("cart-empty");
  const cartTotal = document.getElementById("cart-total");
  const itemsInput = document.getElementById("items-input");
  const clearButton = document.getElementById("clear-cart");
  const form = document.getElementById("order-form");
  const clientSelect = document.getElementById("client-select");
  const addressInput = document.getElementById("address");
  const addressBlock = document.getElementById("address-block");
  const typeDelivery = document.getElementById("type-delivery");
  const typePickup = document.getElementById("type-pickup");

  if (!form || !cartItems) {
    return;
  }

  function formatMoney(value) {
    return String(value).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  }

  function total() {
    return Object.values(cart).reduce(function (sum, item) {
      return sum + item.price * item.qty;
    }, 0);
  }

  function render() {
    cartItems.innerHTML = "";
    const entries = Object.entries(cart);

    cartEmpty.hidden = entries.length > 0;

    entries.forEach(function (entry) {
      const id = entry[0];
      const item = entry[1];

      const row = document.createElement("div");
      row.className = "d-flex justify-content-between align-items-center py-2 border-bottom";

      const info = document.createElement("div");
      info.className = "me-2";
      const name = document.createElement("div");
      name.className = "small fw-semibold";
      name.textContent = item.name;
      const price = document.createElement("div");
      price.className = "small text-muted";
      price.textContent = formatMoney(item.price) + " ₽ / шт.";
      info.appendChild(name);
      info.appendChild(price);

      const controls = document.createElement("div");
      controls.className = "d-flex align-items-center gap-1";

      const minus = document.createElement("button");
      minus.type = "button";
      minus.className = "btn btn-sm btn-outline-secondary";
      minus.textContent = "−";
      minus.addEventListener("click", function () {
        changeQty(id, -1);
      });

      const qty = document.createElement("span");
      qty.className = "px-2 fw-semibold";
      qty.textContent = item.qty;

      const plus = document.createElement("button");
      plus.type = "button";
      plus.className = "btn btn-sm btn-outline-secondary";
      plus.textContent = "+";
      plus.addEventListener("click", function () {
        changeQty(id, 1);
      });

      controls.appendChild(minus);
      controls.appendChild(qty);
      controls.appendChild(plus);

      row.appendChild(info);
      row.appendChild(controls);
      cartItems.appendChild(row);
    });

    cartTotal.textContent = formatMoney(total());
    itemsInput.value = JSON.stringify(
      Object.entries(cart).map(function (entry) {
        return { id: Number(entry[0]), qty: entry[1].qty };
      })
    );
  }

  function changeQty(id, delta) {
    if (!cart[id]) {
      return;
    }
    cart[id].qty += delta;
    if (cart[id].qty <= 0) {
      delete cart[id];
    }
    render();
  }

  document.querySelectorAll(".add-to-cart").forEach(function (button) {
    button.addEventListener("click", function () {
      const id = button.dataset.id;
      const price = Number(button.dataset.price);

      if (!cart[id]) {
        cart[id] = { name: button.dataset.name, price: price, qty: 0 };
      }
      cart[id].qty += 1;
      render();
    });
  });

  clearButton.addEventListener("click", function () {
    Object.keys(cart).forEach(function (id) {
      delete cart[id];
    });
    render();
  });

  function toggleAddress() {
    const delivery = typeDelivery && typeDelivery.checked;
    addressBlock.hidden = !delivery;
    addressInput.required = delivery;
    if (delivery && !addressInput.value && clientSelect) {
      fillAddressFromClient();
    }
  }

  function fillAddressFromClient() {
    if (!clientSelect || !addressInput) {
      return;
    }
    const option = clientSelect.options[clientSelect.selectedIndex];
    const address = option ? option.dataset.address : "";
    if (address) {
      addressInput.value = address;
    }
  }

  if (typePickup) {
    typePickup.addEventListener("change", toggleAddress);
  }
  if (typeDelivery) {
    typeDelivery.addEventListener("change", toggleAddress);
  }
  if (clientSelect) {
    clientSelect.addEventListener("change", function () {
      if (typeDelivery && typeDelivery.checked) {
        fillAddressFromClient();
      }
    });
  }

  form.addEventListener("submit", function (event) {
    if (Object.keys(cart).length === 0) {
      event.preventDefault();
      window.alert("Корзина пуста — добавьте хотя бы одну позицию.");
      return;
    }
    if (typeDelivery && typeDelivery.checked && !addressInput.value.trim()) {
      event.preventDefault();
      addressInput.focus();
      window.alert("Для доставки укажите адрес.");
    }
  });

  document.querySelectorAll("#category-filter [data-filter]").forEach(function (button) {
    button.addEventListener("click", function () {
      document.querySelectorAll("#category-filter .nav-link").forEach(function (link) {
        link.classList.remove("active");
      });
      button.classList.add("active");

      const filter = button.dataset.filter;
      document.querySelectorAll(".catalog-section").forEach(function (section) {
        section.hidden = filter !== "all" && section.dataset.category !== filter;
      });
    });
  });

  toggleAddress();
  render();
})();
