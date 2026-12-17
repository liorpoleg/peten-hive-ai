package hive

type Client interface {
	SetToken(token string)
	Token() string
	UpdateAssignmentDescription(assignmentID int, description string)
}
