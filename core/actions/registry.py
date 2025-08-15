from jira_monitor.core.actions.status import StatusAction
from jira_monitor.core.actions.assignee import AssigneeAction
from jira_monitor.core.actions.comment import CommentAction
from jira_monitor.core.actions.change import ChangeAction


ACTIONS = {
    "status": StatusAction(),
    "assign": AssigneeAction(),
    "comment": CommentAction(),
    "change": ChangeAction(),
}
