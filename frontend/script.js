// Relative URLs: the page is served by the same FastAPI app as the API.

const sendResult = document.getElementById("send-result");
const historyMessage = document.getElementById("history-message");
const historyBody = document.getElementById("history-body");

function showMessage(element, text, isError) {
  element.textContent = text;
  element.className = isError ? "result error" : "result success";
}

// Error responses look like {"detail": "..."}.
async function readError(response) {
  try {
    const body = await response.json();
    return body.detail || "Request failed (" + response.status + ")";
  } catch (e) {
    return "Request failed (" + response.status + ")";
  }
}

document.getElementById("send-form").addEventListener("submit", async (event) => {
  event.preventDefault();

  const payload = {
    customerId: Number(document.getElementById("send-customer").value),
    recipientId: Number(document.getElementById("send-recipient").value),
    // Sent exactly as typed, so the backend does the validation.
    amount: document.getElementById("send-amount").value,
  };

  const response = await fetch("/transfers", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    showMessage(sendResult, await readError(response), true);
    return;
  }

  const transfer = await response.json();
  showMessage(
    sendResult,
    "Transfer " + transfer.id + " created. Fee " + transfer.fee +
      ", total " + transfer.total + ", status " + transfer.status,
    false
  );

  // Show the new transfer in that customer's history.
  document.getElementById("history-customer").value = transfer.customerId;
  loadHistory();
});

document.getElementById("history-form").addEventListener("submit", (event) => {
  event.preventDefault();
  loadHistory();
});

async function loadHistory() {
  const customerId = document.getElementById("history-customer").value;
  const status = document.getElementById("history-status").value;

  let url = "/customers/" + encodeURIComponent(customerId) + "/transfers";
  if (status) {
    url += "?status=" + status;
  }

  const response = await fetch(url);
  if (!response.ok) {
    historyBody.textContent = "";
    showMessage(historyMessage, await readError(response), true);
    return;
  }

  const transfers = await response.json();
  historyMessage.textContent = "";
  historyMessage.className = "result";
  renderRows(transfers);
  if (transfers.length === 0) {
    showMessage(historyMessage, "No transfers found.", false);
  }
}

function addCell(row, text) {
  const cell = document.createElement("td");
  cell.textContent = text; // textContent, never innerHTML: prevents script injection
  row.appendChild(cell);
  return cell;
}

function renderRows(transfers) {
  historyBody.textContent = "";

  for (const transfer of transfers) {
    const row = document.createElement("tr");
    addCell(row, transfer.id);
    addCell(row, transfer.recipientId);
    addCell(row, transfer.amount);
    addCell(row, transfer.fee);
    addCell(row, transfer.total);

    const statusCell = addCell(row, "");
    const badge = document.createElement("span");
    badge.className = "badge badge-" + transfer.status;
    badge.textContent = transfer.status;
    statusCell.appendChild(badge);

    addCell(row, new Date(transfer.createdAt).toLocaleString());

    // Only PENDING transfers can be cancelled.
    const actionCell = addCell(row, "");
    if (transfer.status === "PENDING") {
      const button = document.createElement("button");
      button.textContent = "Cancel";
      button.addEventListener("click", () => cancelTransfer(transfer.id));
      actionCell.appendChild(button);
    }

    historyBody.appendChild(row);
  }
}

async function cancelTransfer(transferId) {
  const response = await fetch("/transfers/" + transferId + "/cancel", {
    method: "PATCH",
  });

  // Reload the list first, then show the result (reloading clears the message).
  await loadHistory();

  if (!response.ok) {
    showMessage(historyMessage, await readError(response), true);
    return;
  }
  const transfer = await response.json();
  showMessage(
    historyMessage,
    "Transfer " + transfer.id + " is now " + transfer.status,
    false
  );
}

loadHistory();
