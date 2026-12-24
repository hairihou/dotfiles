---
name: ooui-design
description: Structure an application's screens around the objects users work with (nouns) instead of the tasks they perform (verbs), with a list and a detail view per object, navigation between related objects, and actions offered after an object is selected. Use when designing or building the screens, navigation, or routing of a web app or business system, and when reviewing one. Not for a surface whose whole job is one task, such as a login page, a checkout, or a one-shot converter, nor for how a single screen is laid out visually.
---

# OOUI Design

Users think in the things they handle, such as an order, a customer, or a document, and decide what to do after they see it. A menu of tasks makes them pick the action before the object, then holds them inside that task's flow. Derive screens from objects first, and turn tasks into actions on those objects.

## Procedure

Work through these in order before writing UI code. Deciding layout or tasks first pulls the structure back toward a task menu.

1. Extract objects: take the nouns from the requirements and write down each one's attributes and its relations to the others. Set the verbs aside. Then test each object name, since a wrong object here becomes a wrong screen in every later step:
   - Merge synonyms, and merge nouns that share a head noun, such as input task and review task, into one object whose difference is an attribute
     - The merged object carries one name everywhere it appears: navigation entry, page title, section heading, column, and button label. A second name for it on screen, such as a People heading under a Members title, is a naming defect whether the text that carries it stays or goes: give that text the object's name, and leave whether the text is needed to the layout step
   - Fold a noun that is only an attribute of another into that object. Text, numbers, and dates, such as a period or a fiscal year, are attributes
   - A name of the form "X's Y", such as assignee's permission, hides an object X: split it into X and Y
   - A word for a layout, such as list, table, or chart, names a view, not an object
   - A verb turned noun that names an act, such as a request to submit, is an action on the object it acts on: the document. One that names a record users keep and come back to, such as an expense claim, stays an object
     - The act and the record often share one word, such as request, booking, or estimate, so the word alone does not decide it. Test whether users look it up again after the act: a booking with a place in the queue that users check and cancel is an object, while an approval that only changes the state of a request is an action on it
   - A chain of one-to-one relations, or a hierarchy deeper than users describe their work, usually means one object was split in two: merge or flatten it
2. Give each main object a collection view (list) and a single view (detail)
   - A collection too large to show in full is still a list: show search or filter results, not an empty search form
   - An object with one instance per user, such as the user's own profile, needs only the single view
   - An object whose attributes all fit in a list row at the longest values they can hold needs only the collection, unless its single view is where its related objects are listed or where an action on it takes more input than a row holds, such as the line items of one invoice and the form that adds one
     - A one-field change, such as a priority picked from a list, is made in the row and calls for no single view
     - A long text attribute, such as a note of several hundred characters, does not fit: the row shows its beginning, and a single view (a page, a drawer, or the row expanded in place) shows it whole
   - An object users only see as a name on other objects and never act on, such as the assignee of a task, needs no views: show the name, and reach its related items by filtering their collections
   - A dialog or drawer that shows a collection or a single object is that view, not a separate kind of screen
3. Connect the views: the root offers the main objects' collections, not a menu of tasks. The root may open one of those collections already filtered for the user's role, such as the open tickets assigned to a support agent, while the other collections stay one step away
   - When items wait on the user's role to act, such as requests to approve or interviews to schedule, that filter holds all of them in one list, longest waiting first. Each row names the action it waits for, shows what the user needs to decide on it, and offers the action or opens the item where the action is. Filters per status stay beside it. With only one filter per status, the user has to open each in turn to learn what to do next
   - The navigation entry of that collection carries the number of items waiting on the user, and no number at zero, so waiting work is noticed from any screen
   - A collection leads to its items, and an item leads to its related objects, so parent-child relations between objects appear as paths between their views
     - The whole row opens the item, and the row shows this before hover, such as by styling the item's name as a link. That name is a real link, so the keyboard and a new tab work too. Other links and actions in the row keep their own targets
     - The open item, the filter, the tab, and the search are held in the URL, so reloading, going back, or sending the link brings up the same view
   - A collection opens single items, never another collection; narrow a collection by filtering it in place
   - A screen the requirements ask for by task or status, such as pending approvals, becomes a saved filter of the object's collection that keeps the requested name as its label, so the request survives without a second collection
   - When reaching a view takes many hops, merge views into one screen instead of nesting deeper
4. Define the main navigation shown on every screen:
   - Every view is reachable from it, and every entry opens a view from step 2: an entry for an object or screen the requirements do not define has nowhere to lead
     - When that leaves one entry, as in an app with one object and one screen, show no navigation: the page title names the collection
   - Order entries by how often users open them, most used first
   - Label each entry with the name of the screen it opens. A vague label such as Home or Other hides the destination: use Dashboard or Settings
   - An entry named after an object opens that object's collection, so it has no child entries
   - When the requirements say which objects or filters each role works from, define the navigation for each role, its first entry being the role's first screen. A user holding several roles sees the entries of all of them. Otherwise, including when roles are only named, define one navigation and list a split by role as an open question rather than inventing what each role opens
5. Place actions on the selected object, in its single view or on items selected in a list. Creating a new item is an action on its collection. An item that cannot exist without a parent chosen first, such as a line item of an invoice, is created from the parent's single view, where the parent's items of that kind are listed. A verb that seems to have no object, such as export, belongs to the object it acts on. An action is something the user does: viewing is not one, nor is processing the system runs on its own. Include domain verbs coarser than create, read, update, and delete, such as approve, reply, or archive, and check that create, edit, duplicate, and delete are present wherever the requirements or the data show users need them. An action neither defines, such as replying on a list requested only for reading, is left out and listed as an open question, not built
6. Stay modeless: the user can leave the current object for another at any point without finishing or cancelling. Use a wizard or a blocking modal only when several steps must complete together because leaving between them would break something, such as a resource held until the last step, and name that reason. An action that needs only a few inputs, such as a reason or an amount, is one step even when it cannot be undone: collect them in place on the object's view
7. Lay out last: decide panes, placement, and visual grouping only now

## Self Check

Answer each before finishing. A "no" calls for changing the structure, not the layout.

- Does every object name pass the name tests in step 1?
- Is the first screen a collection of objects rather than a set of task buttons?
- Does every main object have both a collection view and a single view, apart from the exceptions in step 2?
- Can the user go from a list to an item, and from an item to its related objects?
- Does reloading or sharing the URL bring back the same item, filter, and search?
- Does every collection open single items rather than another collection?
- Is every view reachable from the main navigation, through entries labeled with the screens they open?
- Does every action appear after its target is selected?
- Can a user whose role has items waiting on it see all of them in one list, and their number from any screen?
- Can the user move to another object in the middle of any work?

## Reviewing Instead of Writing

Run the self check against the screens. For each "no", report the task-first element (menu entry, wizard, modal, or verb-labeled button) and the object-first structure that replaces it. A "no" is a finding even when its fix is undecided or another guideline in use governs the element: report it with the others and state the open choice, not as an aside. An object, view, or action that nothing on the screens or in the request defines is not a "no": list it under questions, apart from the findings.
