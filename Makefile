PLUGIN_NAME = theme_manager
VERSION = $(shell grep '^version=' metadata.txt | cut -d= -f2)
ZIP_NAME = $(PLUGIN_NAME)-$(VERSION).zip

SOURCES = \
	__init__.py \
	metadata.txt \
	theme_manager.py \
	theme_manager_dockwidget.py \
	icon.svg

QGIS_PLUGINDIR ?= $(HOME)/.local/share/QGIS/QGIS3/profiles/default/python/plugins

.PHONY: zip clean deploy undeploy

zip: $(ZIP_NAME)

$(ZIP_NAME): $(SOURCES)
	@rm -f $(ZIP_NAME)
	@mkdir -p build/$(PLUGIN_NAME)
	@cp $(SOURCES) build/$(PLUGIN_NAME)/
	@cd build && zip -r ../$(ZIP_NAME) $(PLUGIN_NAME)/
	@rm -rf build
	@echo "Created $(ZIP_NAME)"

clean:
	rm -rf build *.zip

deploy: $(SOURCES)
	@mkdir -p $(QGIS_PLUGINDIR)/$(PLUGIN_NAME)
	@cp $(SOURCES) $(QGIS_PLUGINDIR)/$(PLUGIN_NAME)/
	@echo "Deployed to $(QGIS_PLUGINDIR)/$(PLUGIN_NAME)"

undeploy:
	@rm -rf $(QGIS_PLUGINDIR)/$(PLUGIN_NAME)
	@echo "Removed $(QGIS_PLUGINDIR)/$(PLUGIN_NAME)"
