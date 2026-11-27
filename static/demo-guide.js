"use strict";
document.addEventListener("click", async event => {
  const button=event.target.closest("[data-copy-phrase]");
  if(!button)return;
  const phrase=button.dataset.copyPhrase;
  try{
    await navigator.clipboard.writeText(phrase);
    document.getElementById("copy-status").textContent="Phrase copied. Return to the workspace and paste it into Research question.";
  }catch{
    const range=document.createRange();range.selectNodeContents(button.closest("article").querySelector(".demo-phrase"));
    const selection=window.getSelection();selection.removeAllRanges();selection.addRange(range);
    document.getElementById("copy-status").textContent="Phrase selected. Press Control+C to copy it.";
  }
});

for (const button of document.querySelectorAll("[data-copy-phrase]")) {
  button.disabled = false;
}
