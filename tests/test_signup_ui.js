const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

class Element {
  constructor() {
    this.children = [];
    this.listeners = {};
    this.value = "";
    this.classList = { add() {}, remove() {} };
  }

  set innerHTML(html) {
    this.html = html;
    this.children = [];
    if (html.includes('class="participants-list"')) {
      this.participantsList = new Element();
    }
  }

  appendChild(child) {
    this.children.push(child);
  }

  querySelector() {
    return this.participantsList;
  }

  setAttribute() {}

  addEventListener(event, callback) {
    this.listeners[event] = callback;
  }
}

async function setup(signupSucceeds) {
  const elements = Object.fromEntries(
    ["activities-list", "activity", "signup-form", "message", "email"].map(
      (id) => [id, new Element()]
    )
  );
  const activity = {
    description: "Chess",
    schedule: "Fridays",
    max_participants: 2,
    participants: ["existing@example.com"],
  };
  let activityRequests = 0;
  elements["signup-form"].reset = () => {
    elements.email.value = "";
    elements.activity.value = "";
  };
  const document = {
    getElementById: (id) => elements[id],
    createElement: () => new Element(),
    addEventListener: (event, callback) => callback(),
  };
  const fetch = async (url, options = {}) => {
    if (options.method === "POST") {
      if (!signupSucceeds) {
        return { ok: false, json: async () => ({ detail: "Already signed up" }) };
      }
      activity.participants.push(new URL(url, "http://localhost").searchParams.get("email"));
      return { ok: true, json: async () => ({ message: "Signed up" }) };
    }
    activityRequests += 1;
    return { ok: true, json: async () => ({ "Chess Club": activity }) };
  };

  const source = fs.readFileSync(path.join(__dirname, "../src/static/app.js"), "utf8");
  vm.runInNewContext(source, { document, fetch, console, setTimeout() {} });
  await new Promise((resolve) => setImmediate(resolve));
  elements.activity.value = "Chess Club";
  elements.email.value = "new@example.com";
  return { elements, getActivityRequests: () => activityRequests };
}

test("successful signup immediately refreshes participants and availability", async () => {
  const { elements, getActivityRequests } = await setup(true);
  await elements["signup-form"].listeners.submit({ preventDefault() {} });

  const card = elements["activities-list"].children[0];
  assert.equal(getActivityRequests(), 2);
  assert.match(card.html, /0 spots left/);
  assert.deepEqual(
    card.participantsList.children.map((item) => item.children[0].textContent),
    ["existing@example.com", "new@example.com"]
  );
  assert.equal(elements.activity.children.length, 1);
  assert.equal(elements.message.textContent, "Signed up");
});

test("failed signup leaves the displayed activities unchanged", async () => {
  const { elements, getActivityRequests } = await setup(false);
  await elements["signup-form"].listeners.submit({ preventDefault() {} });

  const card = elements["activities-list"].children[0];
  assert.equal(getActivityRequests(), 1);
  assert.match(card.html, /1 spots left/);
  assert.equal(card.participantsList.children.length, 1);
  assert.equal(elements.message.textContent, "Already signed up");
});
