#!/bin/sh

echo install stage started
aws --version
npm install
pip install --upgrade pip
sh scripts/build-python-layer.sh
sh scripts/build-font-layer.sh
echo install stage completed
echo deploying application
serverless deploy -s ${STAGE} -r $REGION --param="key=${DEPLOYMENT_ENV}" --verbose
if [ $? -ne 0 ]; then
  echo 'Build Failed'
  exit 1
else
  echo application deployed
fi
