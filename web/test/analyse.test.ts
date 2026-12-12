import assert from "node:assert/strict";
import { test } from "node:test";
import { analyseLinks, presentFacts } from "../src/lib/analyse.ts";

const SHORTENER = "A link shortener hides the real destination";
const only = (text: string) => {
  const links = analyseLinks(text);
  assert.equal(links.length, 1, `expected one link in ${JSON.stringify(text)}`);
  return links[0];
};

test("finds shortener links written without http", () => {
  for (const host of ["bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "rb.gy", "is.gd", "tiny.cc", "shorturl.at", "ow.ly", "buff.ly"]) {
    const text = `Claim your refund now ${host}/ab12`;
    assert.ok(only(text).notes.includes(SHORTENER), host);
    assert.ok(presentFacts(text).has("Link"), host);
  }
});

test("recognises a shortener behind www", () => {
  assert.ok(only("https://www.bit.ly/ab12").notes.includes(SHORTENER));
});

test("reports the real destination when an address hides it behind @", () => {
  const link = only("Verify at https://sbi.co.in@evil.example.com/kyc");
  assert.equal(link.host, "evil.example.com");
  assert.ok(link.notes.includes("The text before @ is not the website. This link goes to evil.example.com"));
});

test("reads a backslash as the end of the host, as browsers do", () => {
  const link = only("https://evil.example.com\\@sbi.co.in/kyc");
  assert.equal(link.host, "evil.example.com");
  assert.deepEqual(link.notes, []);
});

test("an @ in the path or query is not a login name", () => {
  const link = only("https://example.com/unsubscribe?email=ravi@example.org");
  assert.equal(link.host, "example.com");
  assert.deepEqual(link.notes, []);
});

test("flags Cyrillic letters posing as English ones", () => {
  const link = only("https://pаytm.com/pay");
  assert.ok(link.notes.includes("Contains Greek or Cyrillic letters that can pass for English ones"));
});

test("drops the Hindi full stop from the end of an address", () => {
  assert.equal(only("यहाँ देखें www.example.com।").host, "www.example.com");
});

test("leaves ordinary text and addresses alone", () => {
  assert.deepEqual(analyseLinks("Mom I reached the hostel, this is good. Call you later."), []);
  assert.deepEqual(analyseLinks("rabbit.lyrics are great"), []);
  assert.deepEqual(only("Pay at https://licindia.in/pay").notes, []);
});
