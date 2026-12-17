package server

import (
	"crypto/tls"
	"errors"
	"fmt"
	"github.com/gofiber/fiber/v2"
	"github.com/hashicorp/go-retryablehttp"
	"gitlab-service/config"
	"gitlab-service/hive"
	"gitlab.com/gitlab-org/api/client-go"
	"log/slog"
	"net/http"
	"slices"
)

var mustHaveScopes = []string{"api", "read_repository", "write_repository"}

type Server struct {
	gitlab *gitlab.Client
	logger *slog.Logger
	hive   hive.Client
	config *config.Config
}

func NewServer(config *config.Config, logger *slog.Logger, hive hive.Client) (*Server, error) {
	httpClient := NewHTTPClient(logger)

	client, err := gitlab.NewClient(config.Gitlab.GitlabToken,
		gitlab.WithBaseURL(config.Gitlab.GitlabAPIURL),
		gitlab.WithHTTPClient(httpClient.StandardClient()))
	if err != nil {
		return nil, fmt.Errorf("failed to create client: %w", err)
	}

	token, _, err := client.PersonalAccessTokens.GetSinglePersonalAccessToken()
	if err != nil {
		return nil, fmt.Errorf("failed to reach gitlab endpoint got: %w", err)
	}

	for _, scope := range mustHaveScopes {
		if !slices.Contains(token.Scopes, scope) {
			return nil, errors.New("token missing " + scope + " scope")
		}
	}

	return &Server{
		gitlab: client,
		logger: logger,
		hive:   hive,
		config: config,
	}, nil
}

func NewHTTPClient(logger *slog.Logger) *retryablehttp.Client {
	httpClient := retryablehttp.NewClient()
	httpClient.Logger = logger

	httpClient.RetryMax = 10
	httpClient.HTTPClient.Transport.(*http.Transport).TLSClientConfig = &tls.Config{InsecureSkipVerify: true}
	return httpClient
}

func requestID(ctx *fiber.Ctx) interface{} {
	return ctx.Context().Value("requestid")
}

func (s *Server) auth(ctx *fiber.Ctx) {
	authToken, ok := ctx.GetReqHeaders()["Authorization"]
	if !ok {
		return
	}
	if authToken[0] != "" && authToken[0] != s.hive.Token() {
		s.hive.SetToken(authToken[0])
	}
}

func (s *Server) requestLogger(ctx *fiber.Ctx, body Request) *slog.Logger {
	return s.logger.With(slog.Group("metadata", slog.String("username", body.UserName),
		slog.Int("assignment_id", body.AssignmentID), slog.Any("requestid", ctx.Context().Value("requestid"))))
}
