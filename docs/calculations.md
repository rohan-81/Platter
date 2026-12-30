# Calculation and state policies

These are application policies for review by the catering operator. No third-party calculation engine was assumed.

## Quantities

1. Use an explicit positive person count on the selection. Otherwise adjust the meal's guest count by its percentage, round to an integer half up and use at least one guest.
2. Select the assigned recipe version or the newest active version for the dish. Match ingredient ranges against the adjusted guest count, with inclusive endpoints. Reject ambiguous active ranges for the same ingredient and version. A missing recipe or an entirely uncovered guest count blocks synchronization.
3. For scaling, look up the active ratio range containing that count and substitute its applicable count. If no range matches, use the active default ratio when configured and otherwise the adjusted count. For prices, crockery, labour and outsourced dishes an exact range also wins over a default. Only one active default is allowed per dish, material, labour kind and shift, or dish and agency respectively. Without a matching rule or default, the dish price applies, no crockery or labour rule is added, and outsourced dishes use the assignment rate.
4. Multiply recipe quantity by selection quantity. Scale by applicable guests divided by base guests, unless the ingredient or material is fixed. Fixed ingredients apply once per selection. Multiply by (100 + wastage percentage) divided by yield percentage.
5. Convert via the product of parent equivalences up to a common root. One child unit represents its equivalence in parent units. Reject incompatible roots and cycles. Round the resulting quantity half up to four places.
6. Use the ingredient rate when present, then the latest active rate effective on the meal date for the approved supplier or the material's default supplier, then the material rate. All rates are per material pricing unit. Round line cost half up to two places.
7. The agency branch replaces in-house ingredients for that selection. A matching agency rule supplies quantity, unit and rate. Otherwise use adjusted guests at the agency rate. Crockery rules run once per meal. Additional manual items remain independent. An approved quantity, supplier, godown and required time take precedence until released. Rates still refresh during synchronization. Changing the supplier for an ingredient or releasing its override marks the order for synchronization. Removing its source is blocked until release.
8. Synchronization previews report changes, then recompute under the tenant lock on apply. The UI returns the change list on apply. The server compares it with a new calculation and rejects changed previews. A preview does not reserve prices. The purchase plan applies received stock in requirement ID order within the selected event. It is a planning calculation. There is no cross-event stock reservation, stock issue ledger or physical count reconciliation.

## Staff scheduling

An assignment without a shift covers the entire meal date. A shift ending at or before its start continues into the following date. The end is exclusive, so consecutive assignments may meet exactly. Conflict checks exclude cancelled bookings and archived or inactive work.

## Costs and billing

- Meal sales equal listed guests times price per guest. Package selection suggests its price. Dish rates are descriptive in per-guest billing. A served-with dish is an explicit selection, so check its recipe for duplicate ingredients.
- Add extras, then distribute the order-level monetary discount by rounding cumulative proportional allocations to paisa. The last line absorbs any remainder. Reject discounts outside the subtotal.
- A meal tax overrides the bill tax. Extras use the bill tax. Local transactions use CGST plus SGST and interstate transactions use IGST. Round tax on each discounted line half up to two decimals. Tax dates are checked against the event or purchase date.
- Costs sum material and outsourced lines plus approved staffing lines. The shift rate multiplies required staff, hourly multiplies hours and required staff, fixed applies once, and per guest multiplies meal guests. Transportation and other costs are staffing categories. Avoid recording an agency fee both as an outsourced rate and as separate labour.
- Guest cost divides by meal covers. Across meals this counts a returning guest again. Profit uses discounted revenue before tax less cost. Margin divides profit by discounted revenue and is undefined at zero revenue.
- A quotation or proforma may take an advance. The order ledger carries payments into its invoice. Refunds reduce net paid and cannot exceed it. Credits reduce the remaining balance. An invoice locks operational editing. Cancellation of an invoiced order requires full credits and a zero net payment. Invoice references are unique within a company.
- Draft → Inquiry → Confirmed without menu → Confirmed → Preparation → Ready → In progress → Completed. New confirmed bookings record the intermediate transitions. Each meal needs a dish from Confirmed onward. Ready requires synchronization. Completed and Cancelled are terminal. The order, document, meal and cost histories are application-level records, with no external tamper-proof storage.
