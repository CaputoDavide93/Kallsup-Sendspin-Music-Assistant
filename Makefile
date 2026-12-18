# One entry point for the checks CI runs. `make check` before every push.
.PHONY: check firmware diagrams test secrets flash social

check: firmware diagrams test ## Everything CI checks

secrets: ## Refuse while firmware/secrets.yaml still holds the example values
	sh tools/check-secrets.sh firmware/secrets.yaml

flash: secrets ## Flash or update the speaker (esphome run); DEVICE=<port or host> to choose one
	esphome run firmware/kallsup-sendspin.yaml $(if $(DEVICE),--device $(DEVICE))

test: ## The secrets check refuses example values
	python3 -m unittest discover -s tests

firmware: ## Validate the ESPHome config in a temporary copy; never touches firmware/secrets.yaml (needs esphome)
	@tmp=$$(mktemp -d) && trap 'rm -r "$$tmp"' EXIT && \
	cp firmware/kallsup-sendspin.yaml "$$tmp/" && \
	sed "s|CHANGE_ME_KEY|$$(openssl rand -base64 32)|" firmware/secrets.yaml.example > "$$tmp/secrets.yaml" && \
	esphome config "$$tmp/kallsup-sendspin.yaml" > /dev/null

diagrams: ## The generated pictures match their generators
	python3 tools/gen_diagram.py --check
	python3 tools/gen_mockups.py --check
	sh tools/brand/check-icon.sh

social: ## Redraw docs/assets/social-preview.png (needs Google Chrome and pillow)
	python3 tools/brand/brand_kit.py social --repo Kallsup-Sendspin-Music-Assistant --name "KALLSUP Sendspin" --tagline "Turn an IKEA KALLSUP into a battery-powered Music Assistant Wi-Fi speaker" --chip "ESPHome" --chip "ESP32-S3" --chip "MAX98357A" --chip "MIT" --icon docs/assets/brand/icon.svg
