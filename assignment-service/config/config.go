package config

import (
	"gitlab.com/gitlab-org/api/client-go"
)

type Gitlab struct {
	GitlabToken  string `env:",required,notEmpty"`
	GitlabAPIURL string `env:"GITLAB_API_URL,required,notEmpty"`
}

type Config struct {
	Port            string `env:"PORT" envDefault:"3000"`
	BisNumber       int    `env:"BIS_NUMBER"`
	ApplicationName string `env:"APP_NAME" envDefault:"Assignment Service"`
	Gitlab          Gitlab
	HiveURL         string                  `env:"HIVE_URL,required,notEmpty"`
	TemplatesPath   string                  `env:"TEMPLATES_PATH,required,notEmpty"`
	Retries         int                     `env:"RETRIES" envDefault:"5"`
	AccessLevel     gitlab.AccessLevelValue `env:"ACCESS_LEVEL" envDefault:"30"`
}
