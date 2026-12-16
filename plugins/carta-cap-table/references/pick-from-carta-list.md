# Pick a value from a Carta list

How to ask the user for a field whose values Carta fixes, such as a termination reason or a
cancel reason. In Carta Web the field is a dropdown: the user cannot type a value. Ask so that
the answer is one value of that list, every time.

`AskUserQuestion` shows at most 4 options in a question, and the host always adds a free-text
option to it. You cannot remove that free-text option, so the rules below also say what to do
with a typed answer.

## The options

- **Each value is its own option**, labelled exactly as Carta spells it in the list. Send that
  label unchanged.
- **Never merge values into one option**, such as *"Other reason: Disability, Retirement or
  Death"*, and never add an option that asks the user to type or name the value.
- **Never offer a value that is not in the list**, and never leave one out.
- Put the value you inferred, or the prefilled value, first, and say in its description where
  it came from.

## More than 4 values

Ask in a chain of cards:

1. The first card shows the 3 most likely values and a fourth option, **More \<noun\>s**,
  whose description names the values it holds.
2. When the user picks it, ask a new card with the values that are left: all of them when 4 or
  fewer are left, else 3 of them and **More \<noun\>s** again.
3. Each value appears on exactly one card. The answer is the one value the user picked.

## A typed answer

The free-text option can return any text. Never send it as the value.

- When the text names one value of the list (ignore case and spaces), use that value.
- When the skill maps the user's words to one value, use that value only if it is in the list,
  and ask the user to confirm it before you send it.
- Else ask the same card again, and say in the question that Carta takes only the values it
  shows.
